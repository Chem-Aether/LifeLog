"""Move repeated inline subway SVGs into a normalized GeoPackage table."""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GPKG = ROOT / "mapserver" / "data" / "subway.gpkg"


def _normalize_existing(connection: sqlite3.Connection, database: Path) -> None:
    rows = connection.execute("SELECT id, data, checksum FROM subway_icon").fetchall()
    if not rows:
        print(f"No icons to normalize: {database}")
        return
    id_map = {old_id: checksum for old_id, _data, checksum in rows}
    if all(old_id == checksum for old_id, _data, checksum in rows):
        # Keep the display names synchronized with the cities using each shared SVG.
        for icon_id, in connection.execute("SELECT id FROM subway_icon").fetchall():
            cities = connection.execute(
                "SELECT DISTINCT city FROM subway_line WHERE icon_id=? AND city IS NOT NULL "
                "AND trim(city)<>'' ORDER BY city",
                (icon_id,),
            ).fetchall()
            connection.execute(
                "UPDATE subway_icon SET name=? WHERE id=?",
                ("、".join(city[0] for city in cities), icon_id),
            )
        connection.commit()
        print(f"Icon IDs already use pure checksums: {database}")
        return

    connection.execute("BEGIN IMMEDIATE")
    connection.execute(
        "CREATE TABLE subway_icon_new (id TEXT PRIMARY KEY, name TEXT, "
        "format TEXT NOT NULL DEFAULT 'svg', data TEXT NOT NULL, "
        "checksum TEXT NOT NULL UNIQUE, other TEXT)"
    )
    for old_id, data, checksum in rows:
        cities = connection.execute(
            "SELECT DISTINCT city FROM subway_line WHERE icon_id=? AND city IS NOT NULL "
            "AND trim(city)<>'' ORDER BY city",
            (old_id,),
        ).fetchall()
        connection.execute(
            "INSERT INTO subway_icon_new (id, name, format, data, checksum) "
            "SELECT ?, ?, format, data, checksum FROM subway_icon WHERE id=?",
            (checksum, "、".join(city[0] for city in cities), old_id),
        )
    for old_id, new_id in id_map.items():
        connection.execute("UPDATE subway_line SET icon_id=? WHERE icon_id=?", (new_id, old_id))
    connection.execute("DROP TABLE subway_icon")
    connection.execute("ALTER TABLE subway_icon_new RENAME TO subway_icon")
    connection.execute(
        "UPDATE gpkg_contents SET last_change=strftime('%Y-%m-%dT%H:%M:%fZ','now') "
        "WHERE table_name IN ('subway_line','subway_icon')"
    )
    connection.commit()
    print(f"Normalized {len(rows)} icon IDs and city names in {database}")


def migrate(database: Path) -> None:
    if not database.is_file():
        raise FileNotFoundError(database)
    backup = database.with_suffix(database.suffix + ".bak")
    if not backup.exists():
        shutil.copy2(database, backup)

    connection = sqlite3.connect(database)
    try:
        connection.execute("PRAGMA foreign_keys=OFF")
        columns = {row[1] for row in connection.execute("PRAGMA table_info(subway_line)")}
        if "icon_id" in columns and "icon" not in columns:
            _normalize_existing(connection, database)
            return
        if "icon" not in columns:
            raise RuntimeError("subway_line has neither the legacy icon nor the new icon_id column")

        rows = connection.execute(
            "SELECT id, name, aliases, city, type, status, color, icon, other FROM subway_line"
        ).fetchall()
        icons: dict[str, tuple[str, str]] = {}
        icon_cities: dict[str, set[str]] = {}
        line_icon_ids: dict[str, str | None] = {}
        for row in rows:
            line_id, city, svg = row[0], row[3], row[7]
            if svg is None or not svg.strip():
                line_icon_ids[line_id] = None
                continue
            checksum = hashlib.sha256(svg.encode("utf-8")).hexdigest()
            icon_id = checksum
            icons.setdefault(icon_id, (svg, checksum))
            if city and city.strip():
                icon_cities.setdefault(icon_id, set()).add(city.strip())
            line_icon_ids[line_id] = icon_id

        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "CREATE TABLE subway_icon (id TEXT PRIMARY KEY, name TEXT, "
            "format TEXT NOT NULL DEFAULT 'svg', data TEXT NOT NULL, "
            "checksum TEXT NOT NULL UNIQUE, other TEXT)"
        )
        connection.executemany(
            "INSERT INTO subway_icon (id, name, format, data, checksum) VALUES (?, ?, 'svg', ?, ?)",
            [(icon_id, "、".join(sorted(icon_cities.get(icon_id, set()))), svg, checksum)
             for icon_id, (svg, checksum) in sorted(icons.items())],
        )
        connection.execute(
            "CREATE TABLE subway_line_new (id TEXT PRIMARY KEY, name TEXT, aliases TEXT, city TEXT, "
            "type TEXT, status TEXT, color TEXT, icon_id TEXT REFERENCES subway_icon(id), other TEXT)"
        )
        connection.executemany(
            "INSERT INTO subway_line_new (id, name, aliases, city, type, status, color, icon_id, other) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:7], line_icon_ids[row[0]], row[8]) for row in rows],
        )
        connection.execute("DROP TABLE subway_line")
        connection.execute("ALTER TABLE subway_line_new RENAME TO subway_line")
        connection.execute(
            "INSERT INTO gpkg_contents (table_name, data_type, identifier, description, last_change) "
            "VALUES ('subway_icon', 'attributes', 'subway_icon', 'Shared subway SVG icons', "
            "strftime('%Y-%m-%dT%H:%M:%fZ','now'))"
        )
        connection.execute(
            "INSERT INTO gpkg_ogr_contents (table_name, feature_count) VALUES ('subway_icon', ?)",
            (len(icons),),
        )
        connection.execute(
            "UPDATE gpkg_ogr_contents SET feature_count=? WHERE table_name='subway_line'",
            (len(rows),),
        )
        connection.execute(
            "UPDATE gpkg_contents SET last_change=strftime('%Y-%m-%dT%H:%M:%fZ','now') "
            "WHERE table_name='subway_line'"
        )
        connection.commit()

        if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("GeoPackage integrity check failed")
        orphan_count = connection.execute(
            "SELECT COUNT(*) FROM subway_line AS line LEFT JOIN subway_icon AS icon "
            "ON icon.id=line.icon_id WHERE line.icon_id IS NOT NULL AND icon.id IS NULL"
        ).fetchone()[0]
        if orphan_count:
            raise RuntimeError(f"Found {orphan_count} subway lines with missing icon references")
        print(f"Migrated {len(rows)} lines to {len(icons)} shared icons. Backup: {backup}")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    migrate(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_GPKG)
