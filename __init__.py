"""
GeoPIP - Point-in-Polygon Library
==================================

A lightweight, dependency-free Python library for point-in-polygon testing.
Supports ray casting, winding number algorithms, and works seamlessly
with GeoJSON, Mapbox, Leaflet, Google Maps, and any coordinate system.

Usage:
    from geopip import Polygon, MultiPolygon, point_in_polygon

    polygon = Polygon([(0,0), (10,0), (10,10), (0,10)])
    polygon.contains(5, 5)  # True
"""

from .core import (
    Polygon,
    MultiPolygon,
    point_in_polygon,
    point_in_polygon_winding,
    points_in_polygon,
    load_geojson_polygon,
    load_geojson_feature,
    load_geojson_feature_collection,
)

__version__ = "1.0.0"
__author__ = "GeoPIP Contributors"
__all__ = [
    "Polygon",
    "MultiPolygon",
    "point_in_polygon",
    "point_in_polygon_winding",
    "points_in_polygon",
    "load_geojson_polygon",
    "load_geojson_feature",
    "load_geojson_feature_collection",
]
