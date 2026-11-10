"""Parser for Amap public-transit route responses."""

from .common import duration_value, parse_coordinate_string

_GEOMETRY_FIELDS = ("coord", "polyline", "drivercoord", "infolist", "geometry")
_LINE_FIELDS = (
    "buslinename", "busline_name", "linename", "line_name", "busname",
    "busline", "bustitle", "lineno", "busno", "routename", "route_name",
    "line",
)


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
            detail = _safe_metadata(leg)
            label = _find_line_label(leg)
            result.append({
                "mode": mode,
                "coordinates": transit_points,
                "transitLabel": label or ("地铁" if mode == "subway" else "公交车"),
                "transitInfo": detail,
            })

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


def _safe_metadata(value, depth=0):
    """Keep useful upstream fields while dropping coordinate-heavy payloads."""
    if depth > 3:
        return None
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            normalized = str(key).lower()
            if any(token in normalized for token in _GEOMETRY_FIELDS):
                continue
            cleaned = _safe_metadata(item, depth + 1)
            if cleaned not in (None, {}, []):
                result[str(key)] = cleaned
        return result
    if isinstance(value, list):
        return [cleaned for item in value[:24]
                if (cleaned := _safe_metadata(item, depth + 1)) not in (None, {}, [])]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value[:300] if isinstance(value, str) else value
    return None


def _find_line_label(value):
    if isinstance(value, dict):
        for wanted in _LINE_FIELDS:
            for key, item in value.items():
                if str(key).lower() == wanted and isinstance(item, (str, int, float)):
                    text = str(item).strip()
                    if text:
                        return text[:120]
        children = value.values()
    elif isinstance(value, list):
        children = value[:24]
    else:
        return None
    for item in children:
        if isinstance(item, (dict, list)):
            label = _find_line_label(item)
            if label:
                return label
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in {"name", "title"} and isinstance(item, (str, int, float)):
                text = str(item).strip()
                if text:
                    return text[:120]
    return None
