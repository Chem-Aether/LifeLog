"""
高德地图地铁网爬虫
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import requests


SCRIPT_DIR = Path(__file__).resolve().parent
AMAP_CONFIG = SCRIPT_DIR.parents[2] / "spyderserver" / "config" / "amap.json"

SUBWAY_ENDPOINT = "https://map.amap.com/service/subway"
LINE_DETAIL_ENDPOINT = "https://ditu.amap.com/ssr/api/getPoiNewbus"

SUBWAY_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://map.amap.com/",
    "Origin": "https://map.amap.com",
}

LINE_DETAIL_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Referer": "https://ditu.amap.com/",
}

_sessions: dict[str, requests.Session] = {}


def _session(kind: str) -> requests.Session:
    if kind not in _sessions:
        session = requests.Session()
        if kind == "line_detail":
            session.headers.update(LINE_DETAIL_HEADERS)
            try:
                config = json.loads(AMAP_CONFIG.read_text(encoding="utf-8"))
            except FileNotFoundError as exc:
                raise RuntimeError(f"找不到高德请求配置：{AMAP_CONFIG}") from exc
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(f"高德请求配置无法读取：{AMAP_CONFIG}") from exc
            cookie = config.get("cookie") if isinstance(config, dict) else None
            if not isinstance(cookie, str) or not cookie.strip():
                raise RuntimeError(f"配置中缺少 cookie：{AMAP_CONFIG}")
            session.headers["Cookie"] = cookie.strip()
        else:
            session.headers.update(SUBWAY_HEADERS)
        _sessions[kind] = session
    return _sessions[kind]


def _get_json(url: str, *, kind: str, params: dict | None = None) -> dict | list:
    response = _session(kind).get(url, params=params, timeout=(10, 40))
    response.raise_for_status()
    response.encoding = "utf-8"
    return response.json()


def get_city_list_json() -> dict | list:
    """获取完整城市列表"""
    url = f"{SUBWAY_ENDPOINT}?_{int(time.time() * 1000)}&srhdata=citylist.json"
    return _get_json(url, kind="subway")


def get_city_network_json(spell: str, adcode: str) -> dict:
    """获取指定城市的地铁逻辑路网"""
    filename = f"{adcode}_drw_{spell}.json"
    url = f"{SUBWAY_ENDPOINT}?_{int(time.time() * 1000)}&srhdata={filename}"
    payload = _get_json(url, kind="subway")
    if not isinstance(payload, dict):
        raise ValueError(f"城市路网响应格式错误：{filename}")
    return payload

def get_city_network_info_json(spell: str, adcode: str) -> dict:
    """获取指定城市的地铁路网连接信息"""
    filename = f"{adcode}_info_{spell}.json"
    url = f"{SUBWAY_ENDPOINT}?_{int(time.time() * 1000)}&srhdata={filename}"
    payload = _get_json(url, kind="subway")
    if not isinstance(payload, dict):
        raise ValueError(f"路网连接层级响应格式错误：{filename}")
    return payload


def get_line_detail_json(line_id: str, city_code: str) -> dict:
    """获取指定地铁线路的详细信息"""
    payload = _get_json(LINE_DETAIL_ENDPOINT, kind="line_detail",
                        params={"id": str(line_id), "city": str(city_code)})
    if not isinstance(payload, dict):
        raise ValueError(f"线路详情响应格式错误：{line_id}")
    return payload
