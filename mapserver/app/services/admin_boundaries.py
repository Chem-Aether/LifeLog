import sqlite3
import json
from contextlib import closing
from functools import lru_cache

from shapely.geometry import LineString, MultiLineString, Point, mapping, shape

from app.settings import ADMIN_BOUNDARIES_PATH
from app.utils.geopackage import decode_geometry


def _connect():
    if not ADMIN_BOUNDARIES_PATH.is_file():
        raise FileNotFoundError(f"Administrative boundary GeoPackage not found: {ADMIN_BOUNDARIES_PATH}")
    connection = sqlite3.connect(f"file:{ADMIN_BOUNDARIES_PATH.as_posix()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def _node(row):
    name = row["name"] or row["name_local"]
    return {
        "id": row["node_id"], "parentId": row["parent_id"],
        "countryCode": row["country_code"], "regionCode": row["source_id"],
        "level": row["level"], "name": name, "nameLocal": row["name_local"],
        "aliases": json.loads(row["aliases"] or "[]"), "type": row["type"],
        "continent": json.loads(row["continent"] or "[]"),
    }


def _record(connection, node_id):
    row = connection.execute("SELECT * FROM admin_boundaries WHERE node_id = ?", (str(node_id),)).fetchone()
    return dict(row) if row else None


def _path(connection, node_id):
    chain, visited = [], set()
    while node_id and node_id not in visited:
        visited.add(node_id)
        row = _record(connection, node_id)
        if not row:
            break
        chain.append(row)
        node_id = row["parent_id"]
    return list(reversed(chain))


@lru_cache(maxsize=5000)
def _region_record_cached(node_id):
    with closing(_connect()) as connection:
        row = _record(connection, node_id)
        if not row:
            return None
        return {"path": [_node(item) for item in _path(connection, node_id)]}


def region_record(node_id):
    return _region_record_cached(str(node_id))


def region_records(node_ids):
    return {node_id: record for node_id in dict.fromkeys(str(value) for value in node_ids if value)
            if (record := region_record(node_id)) is not None}


def boundary_row(node_id):
    with closing(_connect()) as connection:
        return _record(connection, node_id)


def boundary_feature(row):
    if not row:
        return None
    geometry = decode_geometry(row["geom"])
    min_lon, min_lat, max_lon, max_lat = geometry.bounds
    return {
        "type": "Feature", "id": row["node_id"],
        "bbox": [min_lon, min_lat, max_lon, max_lat],
        "properties": _node(row),
        "geometry": mapping(geometry),
    }


def search(keyword, level=0, country_code=None, limit=20):
    like = f"%{keyword[:80]}%"
    with closing(_connect()) as connection:
        rows = connection.execute(
            "SELECT * FROM admin_boundaries WHERE (name LIKE ? OR name_local LIKE ? OR aliases LIKE ? OR source_id LIKE ?) "
            "AND (? = 0 OR level = ?) AND (? IS NULL OR country_code = ?) "
            "ORDER BY CASE WHEN name = ? OR name_local = ? OR source_id = ? THEN 0 ELSE 1 END, level, name LIMIT ?",
            (like, like, like, like, level, level, country_code, country_code, keyword, keyword, keyword, limit),
        ).fetchall()
        results = []
        for raw in rows:
            row = dict(raw)
            results.append({
                "path": [_node(item) for item in _path(connection, row["node_id"])],
            })
        return results


def search_boundaries(keyword, level=0, limit=20):
    like = f"%{keyword[:80]}%"
    with closing(_connect()) as connection:
        rows = connection.execute(
            "SELECT * FROM admin_boundaries WHERE (name LIKE ? OR name_local LIKE ? OR aliases LIKE ? OR source_id LIKE ?) "
            "AND (? = 0 OR level = ?) ORDER BY level DESC, name LIMIT ?",
            (like, like, like, like, level, level, limit),
        ).fetchall()
        results = []
        for raw in rows:
            row = dict(raw)
            point = decode_geometry(row["geom"]).representative_point()
            results.append({
                "type": "region", "id": row["node_id"], "name": row["name"] or row["name_local"],
                "longitude": point.x, "latitude": point.y, "region": _node(row),
            })
        return results


@lru_cache(maxsize=5000)
def _reverse_cached(longitude, latitude):
    point = Point(longitude, latitude)
    with closing(_connect()) as connection:
        rows = connection.execute(
            "SELECT b.* FROM rtree_admin_boundaries_geom r "
            "JOIN admin_boundaries b ON b.fid = r.id "
            "WHERE r.minx <= ? AND r.maxx >= ? AND r.miny <= ? AND r.maxy >= ? "
            "ORDER BY b.level DESC",
            (longitude, longitude, latitude, latitude),
        ).fetchall()
        matched = []
        for raw in rows:
            row = dict(raw)
            geometry = decode_geometry(row["geom"])
            if geometry.covers(point):
                matched.append((row, geometry.area))
        matched.sort(key=lambda item: (-item[0]["level"], item[1], item[0]["node_id"]))
        matched = [row for row, _area in matched]
        chain = _path(connection, matched[0]["node_id"]) if matched else []
    nodes = [_node(row) for row in chain]
    return {
        "longitude": longitude, "latitude": latitude, "path": nodes,
    }


def reverse(longitude, latitude):
    return _reverse_cached(round(longitude, 5), round(latitude, 5))


def route_intersections(routes):
    found = {}
    with closing(_connect()) as connection:
        for item in routes:
            line = shape(item.geometry)
            if not isinstance(line, (LineString, MultiLineString)) or line.is_empty:
                continue
            min_x, min_y, max_x, max_y = line.bounds
            candidates = connection.execute(
                "SELECT b.* FROM rtree_admin_boundaries_geom r "
                "JOIN admin_boundaries b ON b.fid = r.id "
                "WHERE r.minx <= ? AND r.maxx >= ? AND r.miny <= ? AND r.maxy >= ? "
                "AND NOT EXISTS (SELECT 1 FROM admin_boundaries child WHERE child.parent_id = b.node_id)",
                (max_x, min_x, max_y, min_y),
            ).fetchall()
            for raw in candidates:
                row = dict(raw)
                region = decode_geometry(row["geom"])
                if not line.intersects(region) or line.intersection(region).length <= 0:
                    continue
                path = [_node(node) for node in _path(connection, row["node_id"])]
                if not path:
                    continue
                key = (item.id, row["node_id"])
                found.setdefault(key, {
                    "routeId": item.id, "regionId": row["node_id"], "path": path,
                })
    return sorted(found.values(), key=lambda region: (region["routeId"], region["regionId"]))
