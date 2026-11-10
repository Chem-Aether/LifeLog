"""Parser for Amap public-transit route responses."""

from route_gpx_common import duration_value, parse_coordinate_string


def find_candidates(document):
    current = document
    for _ in range(4):
        if isinstance(current, dict) and isinstance(current.get("buslist"), list):
            return current["buslist"]
        if not isinstance(current, dict):
            break
        current = current.get("data")
    raise ValueError("找不到公交候选路线 data.buslist")


def matches(document):
    try:
        return bool(find_candidates(document))
    except (TypeError, ValueError):
        return False


def extract_route(route):
    """Return separate walking and public-transit segments for one candidate."""
    if not isinstance(route, dict):
        raise ValueError("公交候选路线格式无效")
    result = []
    for leg in route.get("segmentlist") or []:
        if not isinstance(leg, dict):
            continue
        walk = leg.get("walk")
        walk_points = []
        if isinstance(walk, dict):
            for item in walk.get("infolist") or []:
                if isinstance(item, dict):
                    walk_points.extend(parse_coordinate_string(item.get("coord")))
        if len(walk_points) >= 2:
            result.append({"mode": "walk", "coordinates": _dedupe(walk_points)})

        transit_points = parse_coordinate_string(leg.get("drivercoord"))
        if len(transit_points) >= 2:
            kind = str(leg.get("bustype", "")).strip().lower()
            mode = "subway" if kind in {"2", "subway", "metro"} else "bus"
            result.append({"mode": mode, "coordinates": transit_points})

    endwalk = route.get("endwalk")
    endwalk_points = []
    if isinstance(endwalk, dict):
        for item in endwalk.get("infolist") or []:
            if isinstance(item, dict):
                endwalk_points.extend(parse_coordinate_string(item.get("coord")))
    if len(endwalk_points) >= 2:
        result.append({"mode": "walk", "coordinates": _dedupe(endwalk_points)})
    if not result:
        raise ValueError("公交候选路线中没有有效路线坐标")
    return result


def _dedupe(points):
    result = []
    for point in points:
        if not result or result[-1] != point:
            result.append(point)
    return result


def estimated_duration(route):
    for key in ("expensetime", "duration"):
        duration = duration_value(route.get(key))
        if duration is not None:
            return duration
    raise ValueError("公交路线缺少预计总耗时字段 expensetime")
