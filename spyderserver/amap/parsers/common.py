"""Small coordinate helpers shared by the Amap route parsers."""

import math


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


def _transform_latitude(x, y):
    value = -100 + 2 * x + 3 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    value += (20 * math.sin(6 * x * math.pi) + 20 * math.sin(2 * x * math.pi)) * 2 / 3
    value += (20 * math.sin(y * math.pi) + 40 * math.sin(y / 3 * math.pi)) * 2 / 3
    value += (160 * math.sin(y / 12 * math.pi) + 320 * math.sin(y * math.pi / 30)) * 2 / 3
    return value


def _transform_longitude(x, y):
    value = 300 + x + 2 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    value += (20 * math.sin(6 * x * math.pi) + 20 * math.sin(2 * x * math.pi)) * 2 / 3
    value += (20 * math.sin(x * math.pi) + 40 * math.sin(x / 3 * math.pi)) * 2 / 3
    value += (150 * math.sin(x / 12 * math.pi) + 300 * math.sin(x / 30 * math.pi)) * 2 / 3
    return value


def gcj02_to_wgs84(longitude, latitude):
    if not (72.004 <= longitude <= 137.8347 and 0.8293 <= latitude <= 55.8271):
        return longitude, latitude
    a, ee = 6378245.0, 0.00669342162296594323
    transformed_lon, transformed_lat = longitude, latitude
    for _ in range(8):
        x, y = transformed_lon - 105.0, transformed_lat - 35.0
        lat_offset = _transform_latitude(x, y)
        lon_offset = _transform_longitude(x, y)
        rad_lat = transformed_lat / 180.0 * math.pi
        magic = 1 - ee * math.sin(rad_lat) ** 2
        sqrt_magic = math.sqrt(magic)
        lat_offset = lat_offset * 180.0 / ((a * (1 - ee)) / (magic * sqrt_magic) * math.pi)
        lon_offset = lon_offset * 180.0 / (a / sqrt_magic * math.cos(rad_lat) * math.pi)
        next_lon, next_lat = longitude - lon_offset, latitude - lat_offset
        if abs(next_lon - transformed_lon) < 1e-7 and abs(next_lat - transformed_lat) < 1e-7:
            transformed_lon, transformed_lat = next_lon, next_lat
            break
        transformed_lon, transformed_lat = next_lon, next_lat
    return transformed_lon, transformed_lat
