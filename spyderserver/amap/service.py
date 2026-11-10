"""Amap web route-planning proxy and GeoJSON conversion."""

import json
import math
import os
from pathlib import Path
import tempfile
from threading import RLock

import requests

from .parsers import bicycle, bus, car, foot
from .parsers.common import gcj02_to_wgs84


CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "amap.json"
BASE_URL = "https://www.amap.com/ssr/api"
ENDPOINTS = {
    "bus": "getBusRoutePlan",
    "car": "getCarRoutePlan",
    "walk": "getWalkRoutePlan",
    "ride": "getRideRoutePlan",
}
PARSERS = {"bus": bus, "car": car, "walk": foot, "ride": bicycle}
ACTIVITY_TYPES = {"bus": "transit", "car": "drive", "walk": "walk", "ride": "bike"}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,"
    "image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}
_COOKIE_LOCK = RLock()
_ACTIVE_COOKIE = None


class AmapError(Exception):
    """An error safe to return through the proxy API."""


def _load_cookie():
    global _ACTIVE_COOKIE
    with _COOKIE_LOCK:
        if _ACTIVE_COOKIE:
            return _ACTIVE_COOKIE
        return reload_cookie()


def reload_cookie():
    """Reload the active Cookie from the local JSON config file."""
    global _ACTIVE_COOKIE
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as config_file:
            config = json.load(config_file)
    except FileNotFoundError as exc:
        raise AmapError("未配置高德 Cookie，请在 spyderserver/config/amap.json 中设置 cookie") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise AmapError("高德配置文件不可读取或 JSON 格式无效") from exc

    cookie = config.get("cookie") if isinstance(config, dict) else None
    if not isinstance(cookie, str) or not cookie.strip():
        raise AmapError("高德配置文件中缺少有效的 cookie")
    with _COOKIE_LOCK:
        _ACTIVE_COOKIE = cookie.strip()
    return _ACTIVE_COOKIE


def update_cookie(cookie):
    """Atomically save a new Cookie and make it active without restarting."""
    if not isinstance(cookie, str) or not cookie.strip() or "\r" in cookie or "\n" in cookie:
        raise AmapError("cookie 必须是非空的单行字符串")
    new_cookie = cookie.strip()
    temporary_path = None
    try:
        with _COOKIE_LOCK:
            try:
                with CONFIG_PATH.open("r", encoding="utf-8") as config_file:
                    config = json.load(config_file)
                if not isinstance(config, dict):
                    config = {}
            except FileNotFoundError:
                config = {}
            CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=CONFIG_PATH.parent,
                prefix=".amap-", suffix=".tmp", delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                json.dump({**config, "cookie": new_cookie}, temporary_file,
                          ensure_ascii=False, indent=2)
                temporary_file.write("\n")
            os.replace(temporary_path, CONFIG_PATH)
            _ACTIVE_COOKIE = new_cookie
    except (OSError, json.JSONDecodeError) as exc:
        raise AmapError("更新高德 Cookie 配置失败") from exc
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink(missing_ok=True)


def _coordinate(value, name):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise AmapError(f"{name} 必须是 [经度, 纬度]")
    try:
        longitude, latitude = (float(item) for item in value)
    except (TypeError, ValueError) as exc:
        raise AmapError(f"{name} 坐标无效") from exc
    if not math.isfinite(longitude) or not math.isfinite(latitude):
        raise AmapError(f"{name} 坐标无效")
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise AmapError(f"{name} 坐标超出范围")
    return longitude, latitude


def _request_params(mode, origin, destination, origin_id=None, destination_id=None):
    lon1, lat1 = origin
    lon2, lat2 = destination
    if mode == "bus":
        params = {"x1": lon1, "y1": lat1, "x2": lon2, "y2": lat2}
    else:
        params = {"fromX": lon1, "fromY": lat1, "toX": lon2, "toY": lat2}
    if origin_id:
        params["poiid1" if mode == "bus" else "originid"] = origin_id
    if destination_id:
        params["poiid2" if mode == "bus" else "destinationid"] = destination_id
    if mode == "ride":
        params["rideType"] = 0
    return params


def _fetch_route(mode, params):
    headers = {**HEADERS, "Cookie": _load_cookie()}
    try:
        response = requests.get(
            f"{BASE_URL}/{ENDPOINTS[mode]}",
            params=params,
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise AmapError("请求高德路径规划服务失败") from exc
    try:
        document = response.json()
    except ValueError as exc:
        content_type = response.headers.get("Content-Type", "未知")
        raise AmapError(f"高德接口未返回 JSON（Content-Type: {content_type}），请检查 Cookie 是否有效") from exc
    if not isinstance(document, dict):
        raise AmapError("高德路径规划服务返回了无效 JSON")
    return document


def _safe_metadata(value, depth=0):
    """Keep route summary fields but omit geometry and verbose step payloads."""
    if depth > 3:
        return None
    if isinstance(value, dict):
        result = {}
        excluded = ("coord", "polyline", "steps", "roads", "segmentlist", "infolist", "drivercoord", "geometry")
        for key, item in value.items():
            normalized = str(key).lower()
            if any(token in normalized for token in excluded):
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


def _route_measure(candidate, names):
    if not isinstance(candidate, dict):
        return None
    for name in names:
        value = candidate.get(name)
        if value is not None and not isinstance(value, (dict, list)):
            return value
    cost = candidate.get("cost")
    if isinstance(cost, dict):
        for name in names:
            value = cost.get(name)
            if value is not None and not isinstance(value, (dict, list)):
                return value
    return None


def _to_geojson(document, mode):
    parser = PARSERS[mode]
    try:
        candidates = parser.find_candidates(document)
    except (TypeError, ValueError, AttributeError) as exc:
        raise AmapError(f"无法识别高德{mode}路线数据：{exc}") from exc
    features = []
    route_summaries = []
    for route_index, candidate in enumerate(candidates, start=1):
        try:
            segments = parser.extract_route(candidate)
        except (TypeError, ValueError, AttributeError):
            continue
        try:
            duration = parser.estimated_duration(candidate)
        except (TypeError, ValueError, AttributeError):
            duration = None
        transit_segments = [
            {
                "segmentIndex": index,
                "type": segment.get("mode"),
                "label": segment.get("transitLabel"),
                "details": segment.get("transitInfo", {}),
            }
            for index, segment in enumerate(segments, start=1)
            if segment.get("mode") in {"bus", "subway"}
        ]
        summary = {
            "routeIndex": route_index,
            "durationSeconds": duration,
            "distanceMeters": _route_measure(candidate, ("distance", "dist", "distanceMeters")),
            "metadata": _safe_metadata(candidate),
            "transit": transit_segments,
        }
        route_summaries.append(summary)
        for segment_index, segment in enumerate(segments, start=1):
            coordinates = [
                list(gcj02_to_wgs84(float(lon), float(lat)))
                for lon, lat in segment["coordinates"]
            ]
            if len(coordinates) < 2:
                continue
            properties = {
                "transport": mode,
                "activityType": ACTIVITY_TYPES[mode],
                "segmentMode": segment.get("mode", ACTIVITY_TYPES[mode]),
                "segmentIndex": segment_index,
                "routeIndex": route_index,
                "routeCount": len(candidates),
                "coordinateSystem": "WGS-84",
                "routeMetadata": summary["metadata"],
            }
            if duration is not None:
                properties["durationSeconds"] = duration
            if segment.get("mode") in {"bus", "subway"}:
                properties["transitType"] = segment["mode"]
                properties["transitLabel"] = segment.get("transitLabel")
                properties["transitInfo"] = segment.get("transitInfo", {})
            features.append({
                "type": "Feature",
                "properties": properties,
                "geometry": {"type": "LineString", "coordinates": coordinates},
            })
    if not features:
        raise AmapError("解析后没有至少包含两个点的有效轨迹线段")
    for feature in features:
        feature["properties"]["routeCount"] = len(route_summaries)
    return {
        "type": "FeatureCollection",
        "properties": {
            "coordinateSystem": "WGS-84",
            "routeCount": len(route_summaries),
            "routes": route_summaries,
        },
        "features": features,
    }


def plan_route(mode, origin, destination, origin_id=None, destination_id=None):
    """Fetch every available route from Amap as WGS-84 GeoJSON."""
    if mode not in ENDPOINTS:
        raise AmapError("交通方式仅支持 bus、car、walk、ride")
    start = _coordinate(origin, "origin")
    end = _coordinate(destination, "destination")
    params = _request_params(mode, start, end, origin_id, destination_id)
    return _to_geojson(_fetch_route(mode, params), mode)
