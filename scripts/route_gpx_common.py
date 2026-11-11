"""Shared coordinate and GPX helpers for route parsers."""

import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mapserver.app.utils.geopackage import gcj02_to_wgs84


GPX_NS = "http://www.topografix.com/GPX/1/1"
LIFELOG_NS = "https://lifelog.local/gpx/extensions/1"
ET.register_namespace("", GPX_NS)
ET.register_namespace("lifelog", LIFELOG_NS)


def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def duration_value(value):
    """Read a non-negative duration in seconds from an Amap field."""
    number = _number(value)
    return max(0, round(number)) if number is not None else None


def parse_coordinate_string(value):
    """Parse Amap lon/lat pairs separated by commas and/or semicolons."""
    if isinstance(value, (list, tuple)):
        if len(value) >= 2 and not isinstance(value[0], (list, tuple, dict)):
            values = list(value)
        else:
            coordinates = []
            for item in value:
                coordinates.extend(parse_coordinate_string(item))
            return coordinates
    elif isinstance(value, str):
        normalized = value.strip().replace(";", ",")
        if not normalized:
            return []
        values = normalized.split(",")
    else:
        return []

    if len(values) % 2:
        raise ValueError("坐标串中的经纬度数量不是偶数")
    coordinates = []
    for index in range(0, len(values), 2):
        lon, lat = _number(values[index]), _number(values[index + 1])
        if lon is None or lat is None or not -180 <= lon <= 180 or not -90 <= lat <= 90:
            raise ValueError("坐标串中包含无效经纬度")
        point = (lon, lat)
        if not coordinates or point != coordinates[-1]:
            coordinates.append(point)
    return coordinates


def parse_start_time(value):
    """Parse a local start time; timezone-less values are treated as China time."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError("起始时间格式无效，请使用 YYYY-MM-DDTHH:MM:SS") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone(timedelta(hours=8)))
    return parsed


def today_start_time():
    """Return midnight today in China Standard Time."""
    china_time = timezone(timedelta(hours=8))
    return datetime.now(china_time).replace(hour=0, minute=0, second=0, microsecond=0)


def _distance_m(first, second):
    radius = 6371008.8
    radians = math.pi / 180
    lat1, lat2 = first[1] * radians, second[1] * radians
    dlat = (second[1] - first[1]) * radians
    dlon = (second[0] - first[0]) * radians
    haversine = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return radius * 2 * math.asin(math.sqrt(min(1, haversine)))


def _interpolate_timestamps(segments, start_time, duration_seconds):
    points = [point for segment in segments for point in segment["coordinates"]]
    if not points:
        return []
    cumulative = [0.0]
    for previous, current in zip(points, points[1:]):
        cumulative.append(cumulative[-1] + _distance_m(previous, current))
    total_distance = cumulative[-1]
    if total_distance <= 0:
        fractions = [index / max(1, len(points) - 1) for index in range(len(points))]
    else:
        fractions = [distance / total_distance for distance in cumulative]
    return [
        (start_time + timedelta(seconds=duration_seconds * fraction)).isoformat(timespec="seconds")
        for fraction in fractions
    ]


def write_gpx(segments, output_path, track_name, activity_type, duration_seconds,
              coordinate_system="gcj02", start_time=None):
    root = ET.Element(f"{{{GPX_NS}}}gpx", {
        "version": "1.1", "creator": "LifeLog Amap route JSON converter",
    })
    metadata = ET.SubElement(root, f"{{{GPX_NS}}}metadata")
    ET.SubElement(metadata, f"{{{GPX_NS}}}name").text = track_name
    track = ET.SubElement(root, f"{{{GPX_NS}}}trk")
    ET.SubElement(track, f"{{{GPX_NS}}}name").text = track_name
    ET.SubElement(track, f"{{{GPX_NS}}}type").text = activity_type

    anchor = start_time or datetime(2000, 1, 1, tzinfo=timezone(timedelta(hours=8)))
    timestamps = iter(_interpolate_timestamps(segments, anchor, duration_seconds))
    point_count = 0
    for route_segment in segments:
        coordinates = route_segment["coordinates"]
        if len(coordinates) < 2:
            continue
        segment = ET.SubElement(track, f"{{{GPX_NS}}}trkseg")
        mode = route_segment.get("mode")
        if mode:
            extensions = ET.SubElement(segment, f"{{{GPX_NS}}}extensions")
            ET.SubElement(extensions, f"{{{LIFELOG_NS}}}mode").text = mode
        for longitude, latitude in coordinates:
            if coordinate_system == "gcj02":
                longitude, latitude = gcj02_to_wgs84(longitude, latitude)
            track_point = ET.SubElement(segment, f"{{{GPX_NS}}}trkpt", {
                "lat": f"{latitude:.7f}", "lon": f"{longitude:.7f}",
            })
            ET.SubElement(track_point, f"{{{GPX_NS}}}time").text = next(timestamps)
            point_count += 1
    if point_count < 2:
        raise ValueError("GPX 至少需要两个轨迹点")
    ET.indent(root, space="  ")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(output_path, encoding="utf-8", xml_declaration=True)
    return point_count
