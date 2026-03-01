"""
Example: Using GeoPIP with Mapbox / GeoJSON data.

This shows how to:
1. Load a GeoJSON polygon (e.g., from Mapbox draw, a file, or an API)
2. Test if GPS coordinates fall inside that polygon
3. Batch-test many points efficiently
"""

from geopip import Polygon, load_geojson_polygon, load_geojson_feature

# ============================================================
# 1. Basic usage - define a polygon directly
# ============================================================

# Define a delivery zone polygon (lon, lat pairs - GeoJSON convention)
delivery_zone = Polygon([
    (-73.9857, 40.7484),   # Empire State Building area
    (-73.9712, 40.7614),   # Midtown East
    (-73.9632, 40.7527),   # UN area
    (-73.9770, 40.7400),   # Gramercy
])

# Check if a customer location is within the delivery zone
customer_lat, customer_lon = 40.7505, -73.9754
if delivery_zone.contains_latlon(customer_lat, customer_lon):
    print("✅ Customer is within delivery zone!")
else:
    print("❌ Customer is outside delivery zone.")


# ============================================================
# 2. Load from GeoJSON (as returned by Mapbox Draw, APIs, files)
# ============================================================

# This is the format you'd get from Mapbox GL Draw, a .geojson file, etc.
geojson_data = {
    "type": "Feature",
    "properties": {"name": "Restricted Area"},
    "geometry": {
        "type": "Polygon",
        "coordinates": [[
            [77.5946, 12.9716],   # Bangalore coordinates
            [77.6200, 12.9716],
            [77.6200, 12.9900],
            [77.5946, 12.9900],
            [77.5946, 12.9716],   # close the ring
        ]]
    }
}

zone = load_geojson_feature(geojson_data)
print(f"\nLoaded zone: {zone}")
print(f"Point (77.61, 12.98) inside? {zone.contains(77.61, 12.98)}")
print(f"Point (77.55, 12.95) inside? {zone.contains(77.55, 12.95)}")


# ============================================================
# 3. Batch testing (e.g., filtering a fleet of vehicles)
# ============================================================

# Suppose you have GPS pings from 5 delivery drivers (lon, lat)
driver_positions = [
    (-73.9780, 40.7500),
    (-73.9600, 40.7555),
    (-73.9900, 40.7300),   # outside
    (-73.9720, 40.7510),
    (-73.9500, 40.7700),   # outside
]

results = delivery_zone.contains_many(driver_positions)
for i, (pos, inside) in enumerate(zip(driver_positions, results)):
    status = "IN ZONE" if inside else "OUT"
    print(f"  Driver {i+1} at {pos}: {status}")


# ============================================================
# 4. Using with a GeoJSON file from disk
# ============================================================

# import json
# with open("my_polygon.geojson") as f:
#     data = json.load(f)
# polygon = load_geojson_polygon(data["geometry"])
# print(polygon.contains_latlon(40.7128, -74.0060))


# ============================================================
# 5. Polygon with holes (e.g., park with a lake excluded)
# ============================================================

park_boundary = [
    (0, 0), (100, 0), (100, 100), (0, 100)
]
lake = [
    (40, 40), (60, 40), (60, 60), (40, 60)
]

park = Polygon(park_boundary, holes=[lake])
print(f"\nPark with lake hole:")
print(f"  (50, 50) in park? {park.contains(50, 50)}")   # False - in the lake
print(f"  (10, 10) in park? {park.contains(10, 10)}")   # True  - on land
print(f"  (50, 50) in lake? Not walkable!")
