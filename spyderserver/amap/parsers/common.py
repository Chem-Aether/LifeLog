"""Small coordinate helpers shared by the Amap route parsers."""

import math
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mapserver.app.utils.geopackage import gcj02_to_wgs84


def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def duration_value(value):
    number = _number(value)
    return max(0, round(number)) if number is not None else None


def parse_coordinate_string(value):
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


