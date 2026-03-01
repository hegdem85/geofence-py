"""
Tests for the GeoPIP library.

Run with:  python -m pytest tests/ -v
"""

import json
import pytest
from geopip import (
    Polygon,
    MultiPolygon,
    point_in_polygon,
    point_in_polygon_winding,
    points_in_polygon,
    load_geojson_polygon,
    load_geojson_feature,
    load_geojson_feature_collection,
)


# ---- Fixtures ----

SQUARE = [(0, 0), (10, 0), (10, 10), (0, 10)]
TRIANGLE = [(0, 0), (5, 10), (10, 0)]
HOLE = [(3, 3), (7, 3), (7, 7), (3, 7)]

# A real-world polygon: approximate boundary of Central Park, NYC (lon, lat)
CENTRAL_PARK = [
    (-73.9819, 40.7681),
    (-73.9580, 40.8006),
    (-73.9492, 40.7968),
    (-73.9731, 40.7644),
]


# ---- Ray Casting Tests ----


class TestRayCasting:
    def test_inside_square(self):
        assert point_in_polygon(5, 5, SQUARE) is True

    def test_outside_square(self):
        assert point_in_polygon(15, 15, SQUARE) is False

    def test_inside_triangle(self):
        assert point_in_polygon(5, 3, TRIANGLE) is True

    def test_outside_triangle(self):
        assert point_in_polygon(0, 10, TRIANGLE) is False

    def test_with_hole_outside_hole(self):
        assert point_in_polygon(1, 1, SQUARE, holes=[HOLE]) is True

    def test_with_hole_inside_hole(self):
        assert point_in_polygon(5, 5, SQUARE, holes=[HOLE]) is False

    def test_negative_coordinates(self):
        poly = [(-10, -10), (0, -10), (0, 0), (-10, 0)]
        assert point_in_polygon(-5, -5, poly) is True
        assert point_in_polygon(5, 5, poly) is False

    def test_large_polygon(self):
        """Test with a polygon having many vertices."""
        import math

        n = 100
        circle = [
            (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n))
            for i in range(n)
        ]
        assert point_in_polygon(0, 0, circle) is True
        assert point_in_polygon(2, 2, circle) is False


# ---- Winding Number Tests ----


class TestWindingNumber:
    def test_inside_square(self):
        assert point_in_polygon_winding(5, 5, SQUARE) is True

    def test_outside_square(self):
        assert point_in_polygon_winding(15, 15, SQUARE) is False

    def test_with_hole(self):
        assert point_in_polygon_winding(5, 5, SQUARE, holes=[HOLE]) is False
        assert point_in_polygon_winding(1, 1, SQUARE, holes=[HOLE]) is True


# ---- Batch Test ----


class TestBatch:
    def test_batch_points(self):
        pts = [(5, 5), (15, 15), (1, 1), (9.9, 9.9)]
        results = points_in_polygon(pts, SQUARE)
        assert results == [True, False, True, True]

    def test_batch_with_winding(self):
        pts = [(5, 5), (15, 15)]
        results = points_in_polygon(pts, SQUARE, algorithm="winding")
        assert results == [True, False]


# ---- Polygon Class Tests ----


class TestPolygonClass:
    def test_contains(self):
        p = Polygon(SQUARE)
        assert p.contains(5, 5) is True
        assert p.contains(15, 15) is False

    def test_contains_latlon(self):
        p = Polygon(SQUARE)
        # lat=5, lon=5 → contains(x=5, y=5)
        assert p.contains_latlon(5, 5) is True

    def test_bbox(self):
        p = Polygon(SQUARE)
        assert p.bbox == (0, 0, 10, 10)

    def test_area(self):
        p = Polygon(SQUARE)
        assert p.area_unsigned == 100.0

    def test_to_geojson(self):
        p = Polygon(SQUARE)
        gj = p.to_geojson()
        assert gj["type"] == "Polygon"
        assert len(gj["coordinates"]) == 1  # one ring, no holes

    def test_too_few_vertices(self):
        with pytest.raises(ValueError):
            Polygon([(0, 0), (1, 1)])

    def test_contains_many(self):
        p = Polygon(SQUARE)
        results = p.contains_many([(5, 5), (15, 15)])
        assert results == [True, False]

    def test_winding_algorithm(self):
        p = Polygon(SQUARE)
        assert p.contains(5, 5, algorithm="winding") is True


# ---- MultiPolygon Tests ----


class TestMultiPolygon:
    def test_contains(self):
        p1 = Polygon([(0, 0), (5, 0), (5, 5), (0, 5)])
        p2 = Polygon([(10, 10), (15, 10), (15, 15), (10, 15)])
        mp = MultiPolygon([p1, p2])
        assert mp.contains(2, 2) is True
        assert mp.contains(12, 12) is True
        assert mp.contains(7, 7) is False

    def test_which_polygon(self):
        p1 = Polygon([(0, 0), (5, 0), (5, 5), (0, 5)])
        p2 = Polygon([(10, 10), (15, 10), (15, 15), (10, 15)])
        mp = MultiPolygon([p1, p2])
        assert mp.which_polygon(2, 2) == 0
        assert mp.which_polygon(12, 12) == 1
        assert mp.which_polygon(7, 7) is None

    def test_to_geojson(self):
        p1 = Polygon(SQUARE)
        mp = MultiPolygon([p1])
        gj = mp.to_geojson()
        assert gj["type"] == "MultiPolygon"


# ---- GeoJSON Loading Tests ----


class TestGeoJSON:
    def test_load_polygon(self):
        gj = {
            "type": "Polygon",
            "coordinates": [
                [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
            ],
        }
        poly = load_geojson_polygon(gj)
        assert isinstance(poly, Polygon)
        assert poly.contains(5, 5)

    def test_load_polygon_from_string(self):
        gj = json.dumps({
            "type": "Polygon",
            "coordinates": [
                [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
            ],
        })
        poly = load_geojson_polygon(gj)
        assert poly.contains(5, 5)

    def test_load_multipolygon(self):
        gj = {
            "type": "MultiPolygon",
            "coordinates": [
                [[[0, 0], [5, 0], [5, 5], [0, 5], [0, 0]]],
                [[[10, 10], [15, 10], [15, 15], [10, 15], [10, 10]]],
            ],
        }
        mp = load_geojson_polygon(gj)
        assert isinstance(mp, MultiPolygon)
        assert mp.contains(2, 2)
        assert mp.contains(12, 12)

    def test_load_feature(self):
        feature = {
            "type": "Feature",
            "properties": {"name": "test"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
                ],
            },
        }
        poly = load_geojson_feature(feature)
        assert poly.contains(5, 5)

    def test_load_feature_collection(self):
        fc = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {},
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [
                            [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
                        ],
                    },
                }
            ],
        }
        polys = load_geojson_feature_collection(fc)
        assert len(polys) == 1
        assert polys[0].contains(5, 5)

    def test_unsupported_type(self):
        with pytest.raises(ValueError):
            load_geojson_polygon({"type": "Point", "coordinates": [0, 0]})


# ---- Geographic / Real-World Tests ----


class TestGeographic:
    def test_central_park(self):
        poly = Polygon(CENTRAL_PARK)
        # Inside Central Park (approx center)
        assert poly.contains_latlon(40.7829, -73.9654) is True
        # Times Square (outside)
        assert poly.contains_latlon(40.7580, -73.9855) is False
