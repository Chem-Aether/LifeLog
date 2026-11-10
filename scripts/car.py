"""Parser for Amap driving-direction route responses."""

from route_gpx_common import duration_value, parse_coordinate_string


def find_candidates(document):
    data = document.get("data") if isinstance(document, dict) else None
    route = data.get("route") if isinstance(data, dict) else None
    candidates = route.get("paths") if isinstance(route, dict) else None
    if isinstance(candidates, list) and candidates:
        return candidates
    raise ValueError("找不到驾车候选路线 data.route.paths")


def matches(document):
    try:
        return bool(find_candidates(document))
    except (AttributeError, TypeError, ValueError):
        return False


def extract_route(path):
    roads = path.get("roads") if isinstance(path, dict) else None
    if not isinstance(roads, list):
        raise ValueError("驾车候选路线缺少 roads 列表")
    coordinates = []
    for road in roads:
        if not isinstance(road, dict):
            continue
        for step in road.get("steps") or []:
            if not isinstance(step, dict):
                continue
            for point in parse_coordinate_string(step.get("polyline", "")):
                if not coordinates or point != coordinates[-1]:
                    coordinates.append(point)
    if len(coordinates) < 2:
        raise ValueError("驾车候选路线中没有足够的 polyline 坐标")
    return [{"mode": "drive", "coordinates": coordinates}]


def estimated_duration(route):
    duration = duration_value(route.get("duration"))
    if duration is not None:
        return duration
    return sum(
        value for road in route.get("roads", []) if isinstance(road, dict)
        for step in road.get("steps", []) if isinstance(step, dict)
        if (value := duration_value(step.get("duration"))) is not None
    )
