#!/usr/bin/env python3
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from shapely import from_wkb

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "data" / "poi.gpkg"
GPKG_EXTENT = "http://www.geopackage.org/spec/#extension_rtree"


def aliases_value(value):
    if not value:
        return []
    try:
        decoded = json.loads(value)
        values = decoded if isinstance(decoded, list) else [decoded]
    except (TypeError, json.JSONDecodeError):
        values = value.split(";")
    return list(dict.fromkeys(str(item).strip() for item in values if str(item).strip()))


def properties_value(row):
    try:
        properties = json.loads(row["tags_json"] or "{}")
    except json.JSONDecodeError:
        properties = {"legacy_tags": row["tags_json"]}
    if not isinstance(properties, dict):
        properties = {"legacy_value": properties}
    for key in (
        "subcategory", "osm_subcategory", "website", "contact:website", "phone",
        "contact:phone", "opening_hours", "wikidata", "wikipedia", "importance",
    ):
        properties.pop(key, None)
    return json.dumps(properties, ensure_ascii=False, separators=(",", ":"))


def drop_old_indexes(connection):
    for trigger in (
        "poi_fts_insert", "poi_fts_update", "poi_fts_delete",
        "rtree_poi_geom_insert", "rtree_poi_geom_update",
        "rtree_poi_geom_update1", "rtree_poi_geom_update2", "rtree_poi_geom_delete",
    ):
        connection.execute(f'DROP TRIGGER IF EXISTS "{trigger}"')
    connection.execute("DROP TABLE IF EXISTS poi_fts")
    connection.execute("DROP TABLE IF EXISTS rtree_poi_geom")


def create_indexes(connection):
    connection.execute("CREATE INDEX idx_poi_category ON poi(category)")
    connection.execute("CREATE INDEX idx_poi_source ON poi(source)")
    connection.execute("CREATE VIRTUAL TABLE poi_fts USING fts5(name,name_zh,aliases,tokenize='trigram')")
    connection.execute("""
        INSERT INTO poi_fts(rowid,name,name_zh,aliases)
        SELECT poi_id,name,coalesce(name_zh,''),aliases FROM poi
    """)
    connection.execute("CREATE VIRTUAL TABLE rtree_poi_geom USING rtree(id,minx,maxx,miny,maxy)")
    spatial_rows = []
    bounds = [float("inf"), float("inf"), float("-inf"), float("-inf")]
    for poi_id, blob in connection.execute("SELECT poi_id,geom FROM poi"):
        point = from_wkb(blob[8:])
        spatial_rows.append((poi_id, point.x, point.x, point.y, point.y))
        bounds[0] = min(bounds[0], point.x)
        bounds[1] = min(bounds[1], point.y)
        bounds[2] = max(bounds[2], point.x)
        bounds[3] = max(bounds[3], point.y)
        if len(spatial_rows) >= 5000:
            connection.executemany("INSERT INTO rtree_poi_geom VALUES (?,?,?,?,?)", spatial_rows)
            spatial_rows.clear()
    if spatial_rows:
        connection.executemany("INSERT INTO rtree_poi_geom VALUES (?,?,?,?,?)", spatial_rows)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    connection.execute(
        "UPDATE gpkg_contents SET last_change=?,min_x=?,min_y=?,max_x=?,max_y=? WHERE table_name='poi'",
        (now, *bounds),
    )
    connection.execute(
        "INSERT OR REPLACE INTO gpkg_extensions "
        "(table_name,column_name,extension_name,definition,scope) VALUES "
        "('poi','geom','gpkg_rtree_index',?,'write-only')", (GPKG_EXTENT,),
    )
    for statement in (
        """CREATE TRIGGER poi_fts_insert AFTER INSERT ON poi BEGIN
            INSERT INTO poi_fts(rowid,name,name_zh,aliases)
            VALUES (NEW.poi_id,NEW.name,coalesce(NEW.name_zh,''),NEW.aliases);
        END""",
        """CREATE TRIGGER poi_fts_delete AFTER DELETE ON poi BEGIN
            DELETE FROM poi_fts WHERE rowid=OLD.poi_id;
        END""",
        """CREATE TRIGGER poi_fts_update AFTER UPDATE OF name,name_zh,aliases ON poi BEGIN
            DELETE FROM poi_fts WHERE rowid=OLD.poi_id;
            INSERT INTO poi_fts(rowid,name,name_zh,aliases)
            VALUES (NEW.poi_id,NEW.name,coalesce(NEW.name_zh,''),NEW.aliases);
        END""",
        """CREATE TRIGGER rtree_poi_geom_insert AFTER INSERT ON poi BEGIN
            INSERT OR REPLACE INTO rtree_poi_geom
            VALUES (NEW.poi_id,ST_MinX(NEW.geom),ST_MaxX(NEW.geom),ST_MinY(NEW.geom),ST_MaxY(NEW.geom));
        END""",
        """CREATE TRIGGER rtree_poi_geom_update AFTER UPDATE OF geom ON poi BEGIN
            INSERT OR REPLACE INTO rtree_poi_geom
            VALUES (NEW.poi_id,ST_MinX(NEW.geom),ST_MaxX(NEW.geom),ST_MinY(NEW.geom),ST_MaxY(NEW.geom));
        END""",
        """CREATE TRIGGER rtree_poi_geom_delete AFTER DELETE ON poi BEGIN
            DELETE FROM rtree_poi_geom WHERE id=OLD.poi_id;
        END""",
    ):
        connection.execute(statement)
    return bounds


def migrate(path):
    if not path.is_file():
        raise FileNotFoundError(f"POI GeoPackage not found: {path}")
    connection = sqlite3.connect(path, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=30000")
    try:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(poi)")]
        expected = ["poi_id", "name", "name_zh", "aliases", "geom", "address", "category", "properties", "source"]
        if columns == expected:
            print("POI schema already matches the target.")
            return
        required = {"poi_id", "name", "name_zh", "aliases", "geom", "address", "category", "subcategory", "source", "website", "phone", "opening_hours", "wikidata", "wikipedia", "importance", "tags_json"}
        if not required.issubset(columns):
            raise RuntimeError(f"Unexpected existing POI schema: {columns}")

        connection.execute("BEGIN IMMEDIATE")
        original_count = connection.execute("SELECT COUNT(*) FROM poi").fetchone()[0]
        drop_old_indexes(connection)
        connection.execute("DROP INDEX IF EXISTS idx_poi_category")
        connection.execute("DROP INDEX IF EXISTS idx_poi_importance")
        connection.execute("ALTER TABLE poi RENAME TO poi_old")
        connection.execute("""
            CREATE TABLE poi (
                poi_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                name_zh TEXT,
                aliases TEXT NOT NULL,
                geom POINT NOT NULL,
                address TEXT,
                category TEXT NOT NULL,
                properties TEXT NOT NULL,
                source TEXT NOT NULL
            )
        """)
        cursor = connection.execute("SELECT * FROM poi_old ORDER BY poi_id")
        insert_sql = """
            INSERT INTO poi(poi_id,name,name_zh,aliases,geom,address,category,properties,source)
            VALUES (?,?,?,?,?,?,?,?,?)
        """
        while rows := cursor.fetchmany(2000):
            values = []
            for raw in rows:
                row = dict(raw)
                values.append((
                    row["poi_id"], row["name"], row["name_zh"],
                    json.dumps(aliases_value(row["aliases"]), ensure_ascii=False, separators=(",", ":")),
                    row["geom"], row["address"], row["category"],
                    properties_value(row), row["source"],
                ))
            connection.executemany(insert_sql, values)
        connection.execute("DROP TABLE poi_old")
        create_indexes(connection)
        connection.execute("UPDATE geo_metadata SET value=? WHERE key='poi.schema_version'", ("2",))
        connection.execute(
            "INSERT OR IGNORE INTO geo_metadata(key,value) VALUES ('poi.schema_version','2')"
        )
        connection.execute(
            "UPDATE geo_metadata SET value=? WHERE key='poi.count'", (str(original_count),)
        )
        if connection.execute("SELECT COUNT(*) FROM poi").fetchone()[0] != original_count:
            raise RuntimeError("POI row count changed during migration")
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"GeoPackage integrity check failed: {integrity}")
        connection.commit()
        print(f"Migrated {original_count:,} POI records in {path}")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate the POI GeoPackage to the compact schema")
    parser.add_argument("--database", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args()
    migrate(args.database.resolve())
