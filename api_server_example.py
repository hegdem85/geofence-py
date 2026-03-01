"""
Example: REST API for point-in-polygon using GeoPIP + Flask.

Endpoints:
    POST /check   - Check if a point is inside a stored polygon
    POST /polygon - Upload a GeoJSON polygon
    POST /batch   - Check multiple points at once

Usage:
    pip install flask geopip
    python api_server_example.py

Then:
    curl -X POST http://localhost:5000/polygon \
         -H "Content-Type: application/json" \
         -d '{"name": "zone1", "geojson": {"type":"Polygon","coordinates":[[[0,0],[10,0],[10,10],[0,10],[0,0]]]}}'

    curl -X POST http://localhost:5000/check \
         -H "Content-Type: application/json" \
         -d '{"zone": "zone1", "lat": 5, "lon": 5}'
"""

from flask import Flask, request, jsonify
from geopip import load_geojson_polygon

app = Flask(__name__)

# In-memory polygon store
zones = {}


@app.route("/polygon", methods=["POST"])
def add_polygon():
    data = request.json
    name = data["name"]
    geojson = data["geojson"]
    zones[name] = load_geojson_polygon(geojson)
    return jsonify({"status": "ok", "zone": name})


@app.route("/check", methods=["POST"])
def check_point():
    data = request.json
    zone_name = data["zone"]
    lat = data["lat"]
    lon = data["lon"]

    if zone_name not in zones:
        return jsonify({"error": f"Zone '{zone_name}' not found"}), 404

    inside = zones[zone_name].contains_latlon(lat, lon)
    return jsonify({"zone": zone_name, "lat": lat, "lon": lon, "inside": inside})


@app.route("/batch", methods=["POST"])
def batch_check():
    data = request.json
    zone_name = data["zone"]
    points = data["points"]  # list of {"lat": ..., "lon": ...}

    if zone_name not in zones:
        return jsonify({"error": f"Zone '{zone_name}' not found"}), 404

    zone = zones[zone_name]
    results = []
    for pt in points:
        inside = zone.contains_latlon(pt["lat"], pt["lon"])
        results.append({"lat": pt["lat"], "lon": pt["lon"], "inside": inside})

    return jsonify({"zone": zone_name, "results": results})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
