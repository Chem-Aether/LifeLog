import argparse
import json
import os
from urllib.request import Request, urlopen

import psycopg2


def reverse_points(map_base_url, points):
    body = json.dumps({"points": points}).encode("utf-8")
    request = Request(
        f"{map_base_url.rstrip('/')}/api/regions/reverse/batch",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=60) as response:
        payload = json.load(response)
    return payload.get("data") or []


def main():
    parser = argparse.ArgumentParser(description="Refresh cached administrative paths for travel footprints")
    parser.add_argument("--all", action="store_true", help="refresh all records with coordinates")
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--map-url", default=os.getenv("MAP_BASE_URL", "http://127.0.0.1:8765"))
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 500:
        parser.error("--batch-size must be between 1 and 500")

    database_url = os.getenv("TRAVEL_DB_URL", "jdbc:postgresql://localhost:5432/travel")
    connection = psycopg2.connect(
        database_url.removeprefix("jdbc:"),
        user=os.getenv("TRAVEL_DB_USERNAME", "postgres"),
        password=os.getenv("TRAVEL_DB_PASSWORD", "123456"),
    )
    updated = 0
    missing = 0
    try:
        with connection.cursor() as cursor:
            condition = "location IS NOT NULL"
            if not args.all:
                condition += " AND (region_path = '[]'::jsonb OR region_id IS NULL)"
            cursor.execute(f"SELECT footprint_id, ST_X(location), ST_Y(location) FROM footprint WHERE {condition} ORDER BY footprint_id")
            rows = cursor.fetchall()

        for start in range(0, len(rows), args.batch_size):
            batch = rows[start:start + args.batch_size]
            points = [
                {"id": footprint_id, "longitude": longitude, "latitude": latitude}
                for footprint_id, longitude, latitude in batch
            ]
            results = {item.get("id"): item for item in reverse_points(args.map_url, points)}
            with connection.cursor() as cursor:
                for footprint_id, _, _ in batch:
                    record = results.get(footprint_id)
                    path = record.get("path") if record else None
                    if not path:
                        missing += 1
                        continue
                    cursor.execute(
                        "UPDATE footprint SET region_id = %s, region_path = %s::jsonb WHERE footprint_id = %s",
                        (path[-1].get("id"), json.dumps(path, ensure_ascii=False), footprint_id),
                    )
                    updated += cursor.rowcount
            connection.commit()
            print(f"Processed {min(start + len(batch), len(rows))}/{len(rows)}")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    print(f"Updated: {updated}; no path returned: {missing}")


if __name__ == "__main__":
    main()
