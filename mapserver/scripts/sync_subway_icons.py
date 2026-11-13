"""Sync city SVG icons into the subway GeoPackage and update line references."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "mapserver" / "data" / "subway.gpkg"
SVG_DIRECTORY = ROOT / "mapserver" / "data" / "source" / "subway" / "subway_svg"
CITY_ALIASES = {
    "澳门": ("澳门", "澳门特别行政区"),
    "香港": ("香港", "香港特别行政区"),
    "湘西州": ("湘西州", "湘西土家族苗族自治州"),
}


def sync_icons(database: Path = DATABASE, svg_directory: Path = SVG_DIRECTORY) -> dict:
    if not database.is_file():
        raise FileNotFoundError(database)
    svg_files = sorted(svg_directory.glob("*.svg"), key=lambda path: path.name.casefold())
    if not svg_files:
        raise FileNotFoundError(f"No SVG icons found in {svg_directory}")

    sources: dict[str, dict] = {}
    city_to_checksum: dict[str, str] = {}
    for svg_file in svg_files:
        svg = svg_file.read_text(encoding="utf-8-sig")
        ET.fromstring(svg)
        checksum = hashlib.sha256(svg.encode("utf-8")).hexdigest()
        source = sources.setdefault(checksum, {"svg": svg, "names": set(), "cities": set()})
        source["names"].add(svg_file.stem)
        for city in CITY_ALIASES.get(svg_file.stem, (svg_file.stem,)):
            city_to_checksum[city] = checksum

    connection = sqlite3.connect(database)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("BEGIN IMMEDIATE")
        cities = {row[0] for row in connection.execute("SELECT DISTINCT city FROM subway_line") if row[0]}
        missing_before = {
            row[0] for row in connection.execute(
                "SELECT DISTINCT city FROM subway_line WHERE icon_id IS NULL AND city IS NOT NULL"
            )
        }
        for city in cities & city_to_checksum.keys():
            sources[city_to_checksum[city]]["cities"].add(city)

        icon_ids: dict[str, str] = {}
        for checksum, source in sources.items():
            existing = connection.execute(
                "SELECT id FROM subway_icon WHERE checksum=?", (checksum,)
            ).fetchone()
            icon_id = existing[0] if existing else checksum
            names = source["cities"] | source["names"]
            name = "、".join(sorted(names))
            if existing:
                connection.execute(
                    "UPDATE subway_icon SET name=?, format='svg', data=? WHERE id=?",
                    (name, source["svg"], icon_id),
                )
            else:
                connection.execute(
                    "INSERT INTO subway_icon (id, name, format, data, checksum) "
                    "VALUES (?, ?, 'svg', ?, ?)",
                    (icon_id, name, source["svg"], checksum),
                )
            icon_ids[checksum] = icon_id

        changed_lines = 0
        updated_cities = set()
        for city in sorted(cities & city_to_checksum.keys()):
            icon_id = icon_ids[city_to_checksum[city]]
            cursor = connection.execute(
                "UPDATE subway_line SET icon_id=? WHERE city=? AND (icon_id IS NULL OR icon_id<>?)",
                (icon_id, city, icon_id),
            )
            changed_lines += cursor.rowcount
            updated_cities.add(city)

        new_checksums = tuple(sources)
        placeholders = ",".join("?" for _ in new_checksums)
        connection.execute(
            "DELETE FROM subway_icon WHERE checksum NOT IN (" + placeholders + ") "
            "AND NOT EXISTS (SELECT 1 FROM subway_line WHERE subway_line.icon_id=subway_icon.id)",
            new_checksums,
        )
        icon_count = connection.execute("SELECT COUNT(*) FROM subway_icon").fetchone()[0]
        connection.execute(
            "UPDATE gpkg_ogr_contents SET feature_count=? WHERE table_name='subway_icon'",
            (icon_count,),
        )
        connection.execute(
            "UPDATE gpkg_contents SET last_change=strftime('%Y-%m-%dT%H:%M:%fZ','now') "
            "WHERE table_name IN ('subway_line','subway_icon')"
        )

        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"GeoPackage integrity check failed: {integrity}")
        orphans = connection.execute(
            "SELECT COUNT(*) FROM subway_line AS line LEFT JOIN subway_icon AS icon "
            "ON icon.id=line.icon_id WHERE line.icon_id IS NOT NULL AND icon.id IS NULL"
        ).fetchone()[0]
        if orphans:
            raise RuntimeError(f"Found {orphans} subway lines with missing icon references")
        foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
        if foreign_key_errors:
            raise RuntimeError(f"GeoPackage foreign key check failed: {foreign_key_errors[:5]}")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    newly_covered_cities = sorted(updated_cities & missing_before)
    return {
        "svg_files": len(svg_files),
        "unique_icons": len(sources),
        "matched_cities": len(updated_cities),
        "updated_lines": changed_lines,
        "icon_rows": icon_count,
        "newly_covered_cities": newly_covered_cities,
    }


if __name__ == "__main__":
    print(json.dumps(sync_icons(), ensure_ascii=False, indent=2))
