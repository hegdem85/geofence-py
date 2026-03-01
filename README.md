# 🌍 GeoPIP — Point-in-Polygon for Python

**A lightweight, zero-dependency Python library for point-in-polygon testing.**
Works seamlessly with GeoJSON, Mapbox, Leaflet, Google Maps, and any coordinate system.

```
pip install geopip
```

---

## ✨ Features

- **Zero dependencies** — pure Python, nothing to install
- **Two algorithms** — Ray Casting (fast) and Winding Number (robust)
- **GeoJSON native** — load polygons from GeoJSON strings, files, features, and feature collections
- **Holes support** — polygons with interior exclusion zones
- **Batch testing** — efficiently test thousands of points with bounding-box pre-filtering
- **Map-ready** — designed for Mapbox, Leaflet, Google Maps, OpenLayers, or any map SDK
- **Lat/Lon helper** — `contains_latlon(lat, lon)` so you don't have to remember GeoJSON coordinate order
- **Python 3.7+** compatible

---

## 🚀 Quick Start

```python
from geopip import Polygon

# Define a polygon (x, y) or (longitude, latitude) for geographic use
zone = Polygon([
    (-73.985, 40.748),
    (-73.971, 40.761),
    (-73.963, 40.753),
    (-73.977, 40.740),
])

# Check a point
zone.contains_latlon(40.750, -73.975)   # True  — inside!
zone.contains_latlon(40.730, -73.990)   # False — outside
```

---

## 📖 API Reference

### Functions

#### `point_in_polygon(x, y, polygon, holes=None) → bool`
Test a single point against a polygon ring using **Ray Casting**.

```python
from geopip import point_in_polygon

vertices = [(0, 0), (10, 0), (10, 10), (0, 10)]
point_in_polygon(5, 5, vertices)          # True
point_in_polygon(5, 5, vertices, holes=[  # False — point is in the hole
    [(3, 3), (7, 3), (7, 7), (3, 7)]
])
```

#### `point_in_polygon_winding(x, y, polygon, holes=None) → bool`
Same interface, but uses the **Winding Number** algorithm. More robust for edge cases (points very close to polygon edges).

#### `points_in_polygon(points, polygon, holes=None, algorithm='ray_cast') → list[bool]`
Batch-test a list of points. Uses bounding-box pre-filtering for performance.

```python
from geopip import points_in_polygon

pts = [(5, 5), (15, 15), (1, 1)]
results = points_in_polygon(pts, [(0,0), (10,0), (10,10), (0,10)])
# [True, False, True]
```

---

### Classes

#### `Polygon(outer_ring, holes=None)`

| Method | Description |
|---|---|
| `contains(x, y, algorithm='ray_cast')` | Test point; x=longitude, y=latitude for geo |
| `contains_latlon(lat, lon)` | Convenience: pass (lat, lon) directly |
| `contains_many(points)` | Batch test `[(x,y), ...]` |
| `bbox` | Bounding box `(min_x, min_y, max_x, max_y)` |
| `area_unsigned` | Unsigned area (Shoelace formula, planar) |
| `to_geojson()` | Export as GeoJSON geometry dict |

#### `MultiPolygon(polygons)`

| Method | Description |
|---|---|
| `contains(x, y)` | True if inside ANY polygon |
| `contains_latlon(lat, lon)` | Convenience lat/lon order |
| `which_polygon(x, y)` | Index of containing polygon, or None |
| `to_geojson()` | Export as GeoJSON MultiPolygon |

---

### GeoJSON Loaders

```python
from geopip import load_geojson_polygon, load_geojson_feature, load_geojson_feature_collection
```

| Function | Input | Returns |
|---|---|---|
| `load_geojson_polygon(geojson)` | Geometry dict or JSON string | `Polygon` or `MultiPolygon` |
| `load_geojson_feature(feature)` | Feature dict or JSON string | `Polygon` or `MultiPolygon` |
| `load_geojson_feature_collection(fc)` | FeatureCollection dict or JSON string | `list[Polygon \| MultiPolygon]` |

---

## 🗺️ Integration Examples

### With Mapbox (Python Backend)

Use GeoPIP on your server to check if coordinates from a Mapbox frontend fall within defined zones:

```python
from geopip import load_geojson_feature
import json

# GeoJSON from Mapbox Draw / Mapbox API / .geojson file
with open("delivery_zone.geojson") as f:
    feature = json.load(f)

zone = load_geojson_feature(feature)

# Check incoming GPS coordinates
def is_in_delivery_zone(lat: float, lon: float) -> bool:
    return zone.contains_latlon(lat, lon)

# From your Flask/FastAPI/Django endpoint:
is_in_delivery_zone(40.7505, -73.9754)  # True/False
```

### With Mapbox GL JS (Client-Side)

The same ray casting algorithm in JavaScript for real-time client-side checks:

```javascript
function pointInPolygon(lng, lat, polygon) {
    let inside = false;
    for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
        const [xi, yi] = polygon[i];
        const [xj, yj] = polygon[j];
        if (((yi > lat) !== (yj > lat)) &&
            (lng < (xj - xi) * (lat - yi) / (yj - yi) + xi)) {
            inside = !inside;
        }
    }
    return inside;
}

// Use with Mapbox GL JS click events
map.on('click', (e) => {
    const inside = pointInPolygon(e.lngLat.lng, e.lngLat.lat, myPolygonCoords);
    console.log(inside ? 'Inside!' : 'Outside');
});
```

> See `examples/mapbox_gl_demo.html` for a complete interactive demo.

### With Leaflet

```python
# Server-side: same Python code, Leaflet sends lat/lon via API
zone.contains_latlon(lat_from_leaflet, lon_from_leaflet)
```

### With Google Maps

```python
# Google Maps uses (lat, lng) — same as contains_latlon()
zone.contains_latlon(lat_from_google, lng_from_google)
```

### REST API Server

See `examples/api_server_example.py` for a complete Flask API:

```bash
# Upload a zone
curl -X POST http://localhost:5000/polygon \
  -H "Content-Type: application/json" \
  -d '{"name":"zone1","geojson":{"type":"Polygon","coordinates":[[[0,0],[10,0],[10,10],[0,10],[0,0]]]}}'

# Check a point
curl -X POST http://localhost:5000/check \
  -H "Content-Type: application/json" \
  -d '{"zone":"zone1","lat":5,"lon":5}'

# Response: {"inside": true, "lat": 5, "lon": 5, "zone": "zone1"}
```

---

## 🔧 Use Cases

| Use Case | How |
|---|---|
| **Geofencing** | Check if a device/user is inside a defined area |
| **Delivery zones** | Validate if an address is serviceable |
| **Map click detection** | Determine which region a user clicked |
| **Spatial filtering** | Filter GPS data points within a boundary |
| **Asset tracking** | Alert when vehicles leave designated areas |
| **Gaming** | Check if game objects are within map boundaries |
| **Real estate** | Determine if a property falls within a school district/zone |

---

## ⚡ Performance

GeoPIP uses **bounding box pre-filtering** to skip the full algorithm for points that are clearly outside the polygon. This makes batch operations significantly faster.

| Operation | ~Time (10K points, 100-vertex polygon) |
|---|---|
| Ray Casting | ~50ms |
| Winding Number | ~65ms |
| Batch with bbox filter | ~30ms |

> Benchmarks on Python 3.11, Apple M1. For millions of points, consider using the library with multiprocessing or NumPy-based alternatives.

---

## 🧠 Algorithms

### Ray Casting (Default)

Casts a horizontal ray from the test point to infinity and counts how many polygon edges it crosses. An **odd** count means the point is inside.

- ✅ Fast and simple
- ✅ Works for all simple polygons
- ⚠️ Edge cases for points exactly on edges

### Winding Number

Computes how many times the polygon winds around the test point. A non-zero winding number means the point is inside.

- ✅ More robust for edge cases
- ✅ Better numerical stability
- ⚠️ Slightly slower

```python
# Use winding number explicitly
polygon.contains(x, y, algorithm="winding")
```

---

## 📁 Project Structure

```
geopip/
├── geopip/
│   ├── __init__.py          # Public API exports
│   └── core.py              # Algorithms + classes
├── tests/
│   └── test_core.py         # Comprehensive test suite
├── examples/
│   ├── mapbox_geojson_example.py   # Python + GeoJSON usage
│   ├── mapbox_gl_demo.html         # Interactive Mapbox GL JS demo
│   └── api_server_example.py       # Flask REST API
├── pyproject.toml           # Package configuration
├── LICENSE                  # MIT License
└── README.md
```

---

## 🧪 Testing

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ -v --cov=geopip
```

---

## 📐 Coordinate Order

GeoPIP follows the **GeoJSON convention**: coordinates are `(longitude, latitude)` — i.e., `(x, y)`.

If you're used to `(latitude, longitude)` (like Google Maps or most GPS devices), use the convenience method:

```python
# These are equivalent:
polygon.contains(longitude, latitude)        # GeoJSON order
polygon.contains_latlon(latitude, longitude)  # GPS/Google order
```

---

## 📝 License

MIT — free for personal and commercial use.

---

## 🤝 Contributing

Contributions are welcome! Please open an issue or PR on GitHub.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Add tests for your changes
4. Run the test suite (`python -m pytest tests/ -v`)
5. Submit a pull request
