import math
import sqlite3
from contextlib import closing
from pathlib import Path

import mapbox_vector_tile
from shapely.geometry import box, mapping
from shapely.ops import transform

from ..utils.geopackage import decode_geometry


WEB_MERCATOR_RADIUS = 6_378_137.0
WEB_MERCATOR_LIMIT = math.pi * WEB_MERCATOR_RADIUS
MVT_EXTENT = 4096
MVT_BUFFER_PIXELS = 64
ROUTES_MIN_ZOOM = 9
STATIONS_MIN_ZOOM = 12


def _to_mercator(x, y, z=None):
    try:
        mx = [WEB_MERCATOR_RADIUS * math.radians(value) for value in x]
        my = [WEB_MERCATOR_RADIUS * math.log(math.tan(math.pi / 4 + math.radians(value) / 2))
              for value in y]
    except TypeError:
        mx = WEB_MERCATOR_RADIUS * math.radians(x)
        my = WEB_MERCATOR_RADIUS * math.log(math.tan(math.pi / 4 + math.radians(y) / 2))
    return (mx, my) if z is None else (mx, my, z)


def _mercator_to_lonlat(x, y):
    longitude = math.degrees(x / WEB_MERCATOR_RADIUS)
    latitude = math.degrees(2 * math.atan(math.exp(y / WEB_MERCATOR_RADIUS)) - math.pi / 2)
    return longitude, latitude


def _tile_bounds(z, x, y):
    count = 1 << z
    width = (2 * WEB_MERCATOR_LIMIT) / count
    left = -WEB_MERCATOR_LIMIT + x * width
    right = left + width
    top = WEB_MERCATOR_LIMIT - y * width
    bottom = top - width
    padding = width * MVT_BUFFER_PIXELS / MVT_EXTENT
    padded = box(max(-WEB_MERCATOR_LIMIT, left - padding),
                 max(-WEB_MERCATOR_LIMIT, bottom - padding),
                 min(WEB_MERCATOR_LIMIT, right + padding),
                 min(WEB_MERCATOR_LIMIT, top + padding))
    west, south = _mercator_to_lonlat(padded.bounds[0], padded.bounds[1])
    east, north = _mercator_to_lonlat(padded.bounds[2], padded.bounds[3])
    return (left, bottom, right, top), padded, (west, south, east, north)


class SubwayTileSource:
    """Build the subway MVT layers that are appended to the PMTiles tile response."""

    def __init__(self, path: Path):
        self.path = path

    def _connect(self):
        if not self.path.is_file():
            return None
        connection = sqlite3.connect(f"file:{self.path.as_posix()}?mode=ro", uri=True)
        connection.row_factory = sqlite3.Row
        return connection

    def get(self, z: int, x: int, y: int):
        if z < ROUTES_MIN_ZOOM or not self.path.is_file():
            return None
        tile_bounds, clip_bounds, query_bounds = _tile_bounds(z, x, y)
        west, south, east, north = query_bounds
        bounds = (west, east, south, north)
        line_features, station_features = [], []
        connection = self._connect()
        if connection is None:
            return None
        with closing(connection):
            route_rows = connection.execute(
                "SELECT route.id, route.line_id, route.src_id, route.dst_id, route.distance, route.geom, "
                "line.name AS line_name, line.city, line.color "
                "FROM subway_route AS route "
                "JOIN subway_line AS line ON line.id=route.line_id "
                "JOIN rtree_subway_route_geom AS bounds ON bounds.id=route.gpkg_fid "
                "WHERE bounds.minx<=? AND bounds.maxx>=? AND bounds.miny<=? AND bounds.maxy>=?",
                (bounds[1], bounds[0], bounds[3], bounds[2]),
            )
            tolerance = (tile_bounds[2] - tile_bounds[0]) / MVT_EXTENT * 0.45
            for row in route_rows:
                geometry = transform(_to_mercator, decode_geometry(row["geom"]))
                geometry = geometry.intersection(clip_bounds)
                if geometry.is_empty:
                    continue
                geometry = geometry.simplify(tolerance, preserve_topology=False)
                if geometry.is_empty:
                    continue
                line_features.append({
                    "geometry": mapping(geometry),
                    "properties": {
                        "id": row["id"], "line_id": row["line_id"],
                        "line_name": row["line_name"] or "", "city": row["city"] or "",
                        "color": row["color"] or "#d13c56", "src_id": row["src_id"],
                        "dst_id": row["dst_id"], "distance": row["distance"] or 0,
                    },
                })

            if z >= STATIONS_MIN_ZOOM:
                sequence_step = {12: 16, 13: 8, 14: 4, 15: 2}.get(z, 1)
                station_rows = connection.execute(
                    "SELECT station.id, station.name, station.line_id, station.sequence, station.geom, "
                    "line.name AS line_name, line.city, line.color, "
                    "line.icon_id, (line.icon_id IS NOT NULL) AS has_icon "
                    "FROM subway_station AS station "
                    "JOIN subway_line AS line ON line.id=station.line_id "
                    "JOIN rtree_subway_station_geom AS bounds ON bounds.id=station.gpkg_fid "
                    "WHERE bounds.minx<=? AND bounds.maxx>=? AND bounds.miny<=? AND bounds.maxy>=?",
                    (bounds[1], bounds[0], bounds[3], bounds[2]),
                )
                for row in station_rows:
                    sequence = int(row["sequence"] or 0)
                    if sequence_step > 1 and sequence not in (0, 1) and sequence % sequence_step:
                        continue
                    geometry = transform(_to_mercator, decode_geometry(row["geom"]))
                    if not clip_bounds.covers(geometry):
                        continue
                    station_features.append({
                        "geometry": mapping(geometry),
                        "properties": {
                            "id": row["id"], "name": row["name"] or "",
                            "line_id": row["line_id"], "line_name": row["line_name"] or "",
                            "city": row["city"] or "", "color": row["color"] or "#d13c56",
                            "sequence": sequence, "icon_id": row["icon_id"],
                            "has_icon": int(row["has_icon"]),
                        },
                    })

        layers = []
        # Source geometries use Web Mercator's north-positive Y axis. The MVT
        # encoder must flip Y into the tile's screen-coordinate axis.
        options = {"extents": MVT_EXTENT, "y_coord_down": False, "quantize_bounds": tile_bounds}
        if line_features:
            layers.append({"name": "subway_route", "features": line_features})
        if station_features:
            layers.append({"name": "subway_station", "features": station_features})
        return mapbox_vector_tile.encode(layers, default_options=options) if layers else None
