import json
import sqlite3
from contextlib import closing

from ..settings import SUBWAY_PATH
from ..utils.geopackage import decode_geometry


MAX_FEATURES = 20_000


def _connect():
    if not SUBWAY_PATH.is_file():
        raise FileNotFoundError(f"Subway GeoPackage not found: {SUBWAY_PATH}")
    connection = sqlite3.connect(f"file:{SUBWAY_PATH.as_posix()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def _other(value):
    if not value:
        return {}
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return value


def lines(city=None, keyword=None, limit=500):
    clauses, parameters = [], []
    if city:
        clauses.append("city = ?")
        parameters.append(city.strip())
    if keyword:
        clauses.append("(name LIKE ? OR aliases LIKE ?)")
        value = f"%{keyword.strip()[:80]}%"
        parameters.extend((value, value))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with closing(_connect()) as connection:
        rows = connection.execute(
            "SELECT id, name, aliases, city, type, status, color, icon_id, other "
            f"FROM subway_line {where} ORDER BY city, name LIMIT ?",
            (*parameters, min(max(int(limit), 1), 1000)),
        ).fetchall()
    return [dict(row) for row in rows]


def _bbox_clause(alias, bbox):
    if bbox is None:
        return "", []
    if len(bbox) != 4:
        raise ValueError("bbox must contain min_lon,min_lat,max_lon,max_lat")
    min_lon, min_lat, max_lon, max_lat = map(float, bbox)
    if not (-180 <= min_lon <= max_lon <= 180 and -90 <= min_lat <= max_lat <= 90):
        raise ValueError("bbox coordinates are outside valid longitude/latitude bounds")
    return (
        f"JOIN rtree_{alias}_geom AS bounds ON bounds.id={alias}.gpkg_fid "
        "AND bounds.minx<=? AND bounds.maxx>=? AND bounds.miny<=? AND bounds.maxy>=? ",
        [max_lon, min_lon, max_lat, min_lat],
    )


def _feature(geometry_blob, feature_id, properties):
    return {
        "type": "Feature",
        "id": feature_id,
        "geometry": decode_geometry(geometry_blob).__geo_interface__,
        "properties": properties,
    }


def geojson(layer="all", city=None, line_id=None, bbox=None, limit=MAX_FEATURES):
    if layer not in {"all", "routes", "stations"}:
        raise ValueError("layer must be one of: all, routes, stations")
    limit = min(max(int(limit), 1), MAX_FEATURES)
    features = []
    with closing(_connect()) as connection:
        if layer in {"all", "routes"}:
            spatial_join, spatial_params = _bbox_clause("subway_route", bbox)
            clauses, parameters = [], list(spatial_params)
            if city:
                clauses.append("line.city = ?")
                parameters.append(city.strip())
            if line_id:
                clauses.append("route.line_id = ?")
                parameters.append(line_id.strip())
            sql = (
                "SELECT route.id, route.line_id, route.src_id, route.dst_id, route.distance, "
                "route.other, route.geom, line.name AS line_name, line.city, line.color "
                "FROM subway_route AS route JOIN subway_line AS line ON line.id=route.line_id "
                f"{spatial_join}"
                + (f"WHERE {' AND '.join(clauses)} " if clauses else "")
                + "ORDER BY route.line_id, route.id LIMIT ?"
            )
            for row in connection.execute(sql, (*parameters, limit)):
                properties = {key: row[key] for key in (
                    "id", "line_id", "src_id", "dst_id", "distance", "line_name", "city", "color"
                )}
                properties["other"] = _other(row["other"])
                features.append(_feature(row["geom"], row["id"], properties))

        if layer in {"all", "stations"}:
            spatial_join, spatial_params = _bbox_clause("subway_station", bbox)
            clauses, parameters = [], list(spatial_params)
            if city:
                clauses.append("line.city = ?")
                parameters.append(city.strip())
            if line_id:
                clauses.append("station.line_id = ?")
                parameters.append(line_id.strip())
            sql = (
                "SELECT station.id, station.name, station.type, station.line_id, station.sequence, "
                "station.other, station.geom, line.name AS line_name, line.city, line.color, "
                "line.icon_id, (line.icon_id IS NOT NULL) AS has_icon "
                "FROM subway_station AS station JOIN subway_line AS line ON line.id=station.line_id "
                f"{spatial_join}"
                + (f"WHERE {' AND '.join(clauses)} " if clauses else "")
                + "ORDER BY station.line_id, station.sequence, station.id LIMIT ?"
            )
            for row in connection.execute(sql, (*parameters, limit)):
                properties = {key: row[key] for key in (
                    "id", "name", "type", "line_id", "sequence", "line_name", "city", "color",
                    "icon_id", "has_icon"
                )}
                properties["other"] = _other(row["other"])
                features.append(_feature(row["geom"], row["id"], properties))
    return {"type": "FeatureCollection", "features": features}
