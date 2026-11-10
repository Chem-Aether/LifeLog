"""Parser for Amap cycling-route responses."""

import re

from route_gpx_common import duration_value, parse_coordinate_string


_BICYCLE_WORDS = re.compile(r"骑行|骑车|自行车|cycling|cycl(?:e|ing)|biking", re.IGNORECASE)


def find_candidates(document):
    candidates = document.get("data") if isinstance(document, dict) else None
    if isinstance(candidates, list) and candidates and all(
        isinstance(route, dict) and isinstance(route.get("steps"), list)
        for route in candidates
    ):
        return candidates
    raise ValueError("找不到骑行候选路线 data[].steps")


def matches(document):
    try:
        candidates = find_candidates(document)
    except (TypeError, ValueError):
        return False
    instructions = " ".join(
        str(step.get("instruction", ""))
        for route in candidates for step in route.get("steps", [])
        if isinstance(step, dict)
    )
    return bool(_BICYCLE_WORDS.search(instructions))


def extract_route(route):
    if not isinstance(route, dict) or not isinstance(route.get("steps"), list):
        raise ValueError("骑行候选路线缺少 steps 列表")
    coordinates = []
    for step in route["steps"]:
        if not isinstance(step, dict):
            continue
        for point in parse_coordinate_string(step.get("polyline", "")):
            if not coordinates or point != coordinates[-1]:
                coordinates.append(point)
    if len(coordinates) < 2:
        raise ValueError("骑行候选路线中没有足够的 polyline 坐标")
    return [{"mode": "bike", "coordinates": coordinates}]


def estimated_duration(route):
    duration = duration_value(route.get("duration"))
    if duration is not None:
        return duration
    cost = route.get("cost")
    duration = duration_value(cost.get("duration") if isinstance(cost, dict) else cost)
    if duration is not None:
        return duration
    return sum(
        value for step in route.get("steps", []) if isinstance(step, dict)
        for cost in [step.get("cost")]
        if (value := duration_value(cost.get("duration") if isinstance(cost, dict) else cost)) is not None
    )
