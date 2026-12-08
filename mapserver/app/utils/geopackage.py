import math

def decode_geometry(blob):
    from shapely import from_wkb

    if not blob or blob[:2] != b"GP":
        raise ValueError("Invalid GeoPackage geometry")
    envelope_sizes = (0, 32, 48, 48, 64)
    envelope = (blob[3] >> 1) & 7
    
    return from_wkb(blob[8 + envelope_sizes[envelope]:])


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
    """Convert one GCJ-02 longitude/latitude pair to WGS-84."""
    if not (72.004 <= longitude <= 137.8347 and 0.8293 <= latitude <= 55.8271):
        return longitude, latitude

    semi_major_axis, eccentricity_squared = 6378245.0, 0.00669342162296594323
    transformed_longitude, transformed_latitude = longitude, latitude
    for _ in range(8):
        x, y = transformed_longitude - 105.0, transformed_latitude - 35.0
        latitude_offset = _transform_latitude(x, y)
        longitude_offset = _transform_longitude(x, y)
        radians = transformed_latitude / 180.0 * math.pi
        magic = 1 - eccentricity_squared * math.sin(radians) ** 2
        sqrt_magic = math.sqrt(magic)
        latitude_offset = latitude_offset * 180.0 / (
            (semi_major_axis * (1 - eccentricity_squared)) / (magic * sqrt_magic) * math.pi
        )
        longitude_offset = longitude_offset * 180.0 / (
            semi_major_axis / sqrt_magic * math.cos(radians) * math.pi
        )
        next_longitude = longitude - longitude_offset
        next_latitude = latitude - latitude_offset
        if abs(next_longitude - transformed_longitude) < 1e-7 and abs(next_latitude - transformed_latitude) < 1e-7:
            transformed_longitude, transformed_latitude = next_longitude, next_latitude
            break
        transformed_longitude, transformed_latitude = next_longitude, next_latitude
    return transformed_longitude, transformed_latitude
