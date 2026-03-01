"""
Core point-in-polygon algorithms and geometry classes.

Implements:
- Ray Casting algorithm (default, fastest for most cases)
- Winding Number algorithm (handles edge cases better)
- Bounding box pre-filtering for performance
- GeoJSON support for interop with web maps
"""

from __future__ import annotations

import json
import math
from typing import List, Tuple, Union, Optional, Dict, Any, Sequence

# Type aliases
Point = Tuple[float, float]
Ring = List[Point]


def _cross_product_2d(o: Point, a: Point, b: Point) -> float:
    """Compute the cross product of vectors OA and OB."""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _bounding_box(ring: Ring) -> Tuple[float, float, float, float]:
    """Compute axis-aligned bounding box (min_x, min_y, max_x, max_y)."""
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def _point_in_bbox(
    x: float, y: float, bbox: Tuple[float, float, float, float]
) -> bool:
    """Check if a point is inside a bounding box."""
    return bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]


def point_in_polygon(
    x: float,
    y: float,
    polygon: Ring,
    holes: Optional[List[Ring]] = None,
) -> bool:
    """
    Determine if a point (x, y) is inside a polygon using the Ray Casting algorithm.

    Parameters
    ----------
    x : float
        X coordinate (longitude for geographic coordinates).
    y : float
        Y coordinate (latitude for geographic coordinates).
    polygon : list of (float, float)
        Ordered list of (x, y) vertices defining the outer ring.
        The polygon is automatically closed if the last vertex != first vertex.
    holes : list of list of (float, float), optional
        List of hole rings. A point inside a hole is considered outside the polygon.

    Returns
    -------
    bool
        True if the point is inside the polygon (and not in any hole).

    Examples
    --------
    >>> point_in_polygon(5, 5, [(0,0), (10,0), (10,10), (0,10)])
    True
    >>> point_in_polygon(15, 15, [(0,0), (10,0), (10,10), (0,10)])
    False
    """
    if not _ray_cast(x, y, polygon):
        return False

    if holes:
        for hole in holes:
            if _ray_cast(x, y, hole):
                return False

    return True


def _ray_cast(x: float, y: float, ring: Ring) -> bool:
    """
    Ray Casting algorithm.
    Casts a horizontal ray from the point to the right and counts edge crossings.
    An odd number of crossings means the point is inside.
    """
    n = len(ring)
    if n < 3:
        return False

    inside = False
    j = n - 1

    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]

        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside

        j = i

    return inside


def point_in_polygon_winding(
    x: float,
    y: float,
    polygon: Ring,
    holes: Optional[List[Ring]] = None,
) -> bool:
    """
    Determine if a point is inside a polygon using the Winding Number algorithm.

    More robust than ray casting for edge cases (points very close to edges).

    Parameters
    ----------
    x : float
        X coordinate (longitude for geographic coordinates).
    y : float
        Y coordinate (latitude for geographic coordinates).
    polygon : list of (float, float)
        Ordered list of vertices defining the outer ring.
    holes : list of list of (float, float), optional
        List of hole rings.

    Returns
    -------
    bool
        True if the point is inside the polygon.
    """
    if _winding_number(x, y, polygon) == 0:
        return False

    if holes:
        for hole in holes:
            if _winding_number(x, y, hole) != 0:
                return False

    return True


def _winding_number(x: float, y: float, ring: Ring) -> int:
    """
    Compute the winding number of a point relative to a polygon ring.
    Returns 0 if the point is outside.
    """
    n = len(ring)
    if n < 3:
        return 0

    wn = 0

    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]

        if y1 <= y:
            if y2 > y:
                if _cross_product_2d((x1, y1), (x2, y2), (x, y)) > 0:
                    wn += 1
        else:
            if y2 <= y:
                if _cross_product_2d((x1, y1), (x2, y2), (x, y)) < 0:
                    wn -= 1

    return wn


def points_in_polygon(
    points: List[Point],
    polygon: Ring,
    holes: Optional[List[Ring]] = None,
    algorithm: str = "ray_cast",
) -> List[bool]:
    """
    Batch test multiple points against a single polygon.

    Uses bounding box pre-filtering for performance.

    Parameters
    ----------
    points : list of (float, float)
        Points to test.
    polygon : list of (float, float)
        Polygon outer ring.
    holes : list of list of (float, float), optional
        Hole rings.
    algorithm : str
        'ray_cast' (default) or 'winding'.

    Returns
    -------
    list of bool
        True/False for each point.
    """
    bbox = _bounding_box(polygon)
    func = point_in_polygon if algorithm == "ray_cast" else point_in_polygon_winding

    results = []
    for px, py in points:
        if not _point_in_bbox(px, py, bbox):
            results.append(False)
        else:
            results.append(func(px, py, polygon, holes))

    return results


# ---------------------------------------------------------------------------
# Polygon & MultiPolygon classes
# ---------------------------------------------------------------------------


class Polygon:
    """
    A polygon geometry with optional holes.

    Designed for easy interop with GeoJSON, Mapbox, Leaflet, and Google Maps.

    Parameters
    ----------
    outer_ring : list of (float, float)
        Vertices of the outer boundary.
        For geographic use: each tuple is (longitude, latitude).
    holes : list of list of (float, float), optional
        Interior rings (holes) to exclude.

    Examples
    --------
    >>> poly = Polygon([(0,0), (10,0), (10,10), (0,10)])
    >>> poly.contains(5, 5)
    True
    >>> poly.contains_latlon(5, 5)   # lat=5, lon=5
    True
    """

    def __init__(self, outer_ring: Ring, holes: Optional[List[Ring]] = None):
        if len(outer_ring) < 3:
            raise ValueError("A polygon must have at least 3 vertices.")
        self.outer_ring = list(outer_ring)
        self.holes = [list(h) for h in holes] if holes else []
        self._bbox = _bounding_box(self.outer_ring)

    def contains(self, x: float, y: float, algorithm: str = "ray_cast") -> bool:
        """
        Test if point (x, y) is inside the polygon.

        For geographic coordinates, x=longitude, y=latitude (GeoJSON convention).
        """
        if not _point_in_bbox(x, y, self._bbox):
            return False
        if algorithm == "winding":
            return point_in_polygon_winding(x, y, self.outer_ring, self.holes)
        return point_in_polygon(x, y, self.outer_ring, self.holes)

    def contains_latlon(self, lat: float, lon: float, algorithm: str = "ray_cast") -> bool:
        """
        Test if a geographic point (latitude, longitude) is inside the polygon.

        This is a convenience method that swaps lat/lon to the GeoJSON (lon, lat) order.
        """
        return self.contains(lon, lat, algorithm)

    def contains_many(
        self, points: List[Point], algorithm: str = "ray_cast"
    ) -> List[bool]:
        """Batch containment test for multiple points."""
        return points_in_polygon(points, self.outer_ring, self.holes, algorithm)

    @property
    def bbox(self) -> Tuple[float, float, float, float]:
        """Bounding box as (min_x, min_y, max_x, max_y)."""
        return self._bbox

    @property
    def area_unsigned(self) -> float:
        """Compute the unsigned area using the Shoelace formula (2D planar)."""
        return abs(_signed_area(self.outer_ring))

    def to_geojson(self) -> Dict[str, Any]:
        """Export the polygon as a GeoJSON geometry dict."""
        coords = [self.outer_ring[:]]
        if self.outer_ring[0] != self.outer_ring[-1]:
            coords[0].append(self.outer_ring[0])
        for hole in self.holes:
            h = hole[:]
            if h[0] != h[-1]:
                h.append(h[0])
            coords.append(h)
        return {"type": "Polygon", "coordinates": coords}

    def __repr__(self) -> str:
        return f"Polygon(vertices={len(self.outer_ring)}, holes={len(self.holes)})"


class MultiPolygon:
    """
    A collection of Polygon objects (equivalent to GeoJSON MultiPolygon).

    Parameters
    ----------
    polygons : list of Polygon
        The polygons in this collection.
    """

    def __init__(self, polygons: List[Polygon]):
        self.polygons = polygons

    def contains(self, x: float, y: float, algorithm: str = "ray_cast") -> bool:
        """Return True if the point is inside ANY polygon in the collection."""
        return any(p.contains(x, y, algorithm) for p in self.polygons)

    def contains_latlon(self, lat: float, lon: float, algorithm: str = "ray_cast") -> bool:
        """Test containment with (lat, lon) convenience order."""
        return self.contains(lon, lat, algorithm)

    def which_polygon(self, x: float, y: float, algorithm: str = "ray_cast") -> Optional[int]:
        """Return the index of the first polygon containing the point, or None."""
        for i, p in enumerate(self.polygons):
            if p.contains(x, y, algorithm):
                return i
        return None

    def to_geojson(self) -> Dict[str, Any]:
        """Export as GeoJSON MultiPolygon geometry dict."""
        return {
            "type": "MultiPolygon",
            "coordinates": [p.to_geojson()["coordinates"] for p in self.polygons],
        }

    def __repr__(self) -> str:
        return f"MultiPolygon(count={len(self.polygons)})"

    def __len__(self) -> int:
        return len(self.polygons)

    def __iter__(self):
        return iter(self.polygons)


# ---------------------------------------------------------------------------
# GeoJSON loaders
# ---------------------------------------------------------------------------


def load_geojson_polygon(geojson: Union[str, Dict]) -> Union[Polygon, MultiPolygon]:
    """
    Load a Polygon or MultiPolygon from a GeoJSON geometry object or JSON string.

    Parameters
    ----------
    geojson : str or dict
        A GeoJSON geometry of type "Polygon" or "MultiPolygon".

    Returns
    -------
    Polygon or MultiPolygon
    """
    if isinstance(geojson, str):
        geojson = json.loads(geojson)

    geom_type = geojson.get("type")
    coords = geojson.get("coordinates")

    if geom_type == "Polygon":
        outer = [tuple(c) for c in coords[0]]
        holes = [[tuple(c) for c in ring] for ring in coords[1:]] if len(coords) > 1 else None
        return Polygon(outer, holes)

    elif geom_type == "MultiPolygon":
        polygons = []
        for poly_coords in coords:
            outer = [tuple(c) for c in poly_coords[0]]
            holes = (
                [[tuple(c) for c in ring] for ring in poly_coords[1:]]
                if len(poly_coords) > 1
                else None
            )
            polygons.append(Polygon(outer, holes))
        return MultiPolygon(polygons)

    else:
        raise ValueError(f"Unsupported GeoJSON geometry type: {geom_type}")


def load_geojson_feature(feature: Union[str, Dict]) -> Union[Polygon, MultiPolygon]:
    """
    Load a polygon from a GeoJSON Feature object.

    Parameters
    ----------
    feature : str or dict
        A GeoJSON Feature with a Polygon or MultiPolygon geometry.

    Returns
    -------
    Polygon or MultiPolygon
    """
    if isinstance(feature, str):
        feature = json.loads(feature)
    return load_geojson_polygon(feature["geometry"])


def load_geojson_feature_collection(
    fc: Union[str, Dict],
) -> List[Union[Polygon, MultiPolygon]]:
    """
    Load all polygon/multipolygon features from a GeoJSON FeatureCollection.

    Parameters
    ----------
    fc : str or dict
        A GeoJSON FeatureCollection.

    Returns
    -------
    list of Polygon or MultiPolygon
    """
    if isinstance(fc, str):
        fc = json.loads(fc)
    results = []
    for feature in fc.get("features", []):
        geom_type = feature.get("geometry", {}).get("type", "")
        if geom_type in ("Polygon", "MultiPolygon"):
            results.append(load_geojson_feature(feature))
    return results


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _signed_area(ring: Ring) -> float:
    """Compute the signed area of a ring using the Shoelace formula."""
    n = len(ring)
    area = 0.0
    for i in range(n):
        j = (i + 1) % n
        area += ring[i][0] * ring[j][1]
        area -= ring[j][0] * ring[i][1]
    return area / 2.0
