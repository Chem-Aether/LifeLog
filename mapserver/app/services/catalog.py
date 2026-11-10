import json
import math
import re
import sqlite3

from ..utils.database import all_rows, one
from ..utils.geopackage import decode_geometry


POI_FIELDS = "poi_id, name, name_zh, aliases, geom, address, category, properties, source"
QUALIFIED_POI_FIELDS = ", ".join(f"p.{field}" for field in POI_FIELDS.split(", "))


def _record(row):
    item = dict(row)
    item.pop("rank", None)
    geometry = decode_geometry(item.pop("geom"))
    item["longitude"], item["latitude"] = geometry.x, geometry.y
    item["id"] = item.pop("poi_id")
    item["nameZh"] = item.pop("name_zh")
    item["aliases"] = json.loads(item["aliases"] or "[]")
    item["properties"] = json.loads(item["properties"] or "{}")
    item["geom"] = {"type": "Point", "coordinates": [item["longitude"], item["latitude"]]}
    return item


def search_pois(keyword, category=None, limit=20):
    keyword = " ".join(keyword.split())[:80]
    if not keyword:
        return []
    terms = [term for term in re.split(r"\s+", keyword) if term]
    if all(len(term) >= 3 for term in terms):
        expression = " AND ".join(f'"{term.replace(chr(34), chr(34) * 2)}"' for term in terms)
        try:
            rows = all_rows(
                f"SELECT {QUALIFIED_POI_FIELDS}, bm25(poi_fts) AS rank "
                "FROM poi_fts JOIN poi p ON p.poi_id = poi_fts.rowid "
                "WHERE poi_fts MATCH ? AND (? IS NULL OR p.category = ?) "
                "ORDER BY CASE WHEN p.name = ? OR p.name_zh = ? THEN 0 "
                "WHEN p.name LIKE ? OR p.name_zh LIKE ? THEN 1 ELSE 2 END, "
                "rank, p.name LIMIT ?",
                (expression, category, category, keyword, keyword, f"{keyword}%", f"{keyword}%", limit),
            )
            if rows:
                return [_record(row) for row in rows]
        except sqlite3.OperationalError:
            pass

    conditions = []
    parameters = []
    for term in terms:
        like = f"%{term}%"
        conditions.append("(name LIKE ? OR name_zh LIKE ? OR aliases LIKE ? OR address LIKE ?)")
        parameters.extend((like, like, like, like))
    rows = all_rows(
        f"SELECT {POI_FIELDS} FROM poi WHERE {' AND '.join(conditions)} "
        "AND (? IS NULL OR category = ?) "
        "ORDER BY CASE WHEN name = ? OR name_zh = ? THEN 0 "
        "WHEN name LIKE ? OR name_zh LIKE ? THEN 1 "
        "WHEN name LIKE ? OR name_zh LIKE ? THEN 2 "
        "WHEN aliases LIKE ? THEN 3 ELSE 4 END, "
        "name LIMIT ?",
        (*parameters, category, category, keyword, keyword, f"{keyword}%", f"{keyword}%",
         f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", limit),
    )
    return [_record(row) for row in rows]


def _distance(longitude, latitude, other_longitude, other_latitude):
    radians = math.radians
    latitude_delta = radians(other_latitude - latitude)
    longitude_delta = radians(other_longitude - longitude)
    value = math.sin(latitude_delta / 2) ** 2 + math.cos(radians(latitude)) * math.cos(radians(other_latitude)) * math.sin(longitude_delta / 2) ** 2
    return round(6371008.8 * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value)))


def nearby_pois(longitude, latitude, radius, category, limit):
    latitude_delta = radius / 111320
    cosine = math.cos(math.radians(latitude))
    longitude_delta = radius / max(111320 * cosine, 1000)
    rows = all_rows(
        f"SELECT {QUALIFIED_POI_FIELDS} FROM rtree_poi_geom r JOIN poi p ON p.poi_id = r.id "
        "WHERE r.minx BETWEEN ? AND ? AND r.miny BETWEEN ? AND ? "
        "AND (? IS NULL OR p.category = ?) "
        "ORDER BY (r.minx - ?) * (r.minx - ?) * ? + (r.miny - ?) * (r.miny - ?) LIMIT 1000",
        (longitude - longitude_delta, longitude + longitude_delta, latitude - latitude_delta,
         latitude + latitude_delta, category, category, longitude, longitude, cosine * cosine,
         latitude, latitude),
    )
    items = []
    for row in rows:
        item = _record(row)
        item["distance"] = _distance(longitude, latitude, item["longitude"], item["latitude"])
        if item["distance"] <= radius:
            items.append(item)
    return sorted(items, key=lambda item: (item["distance"], item["name"]))[:limit]


def poi_by_id(identifier):
    row = one(f"SELECT {POI_FIELDS} FROM poi WHERE poi_id = ?", (identifier,))
    return _record(row) if row else None
