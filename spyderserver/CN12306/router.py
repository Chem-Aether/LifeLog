from fastapi import APIRouter

from CN12306.stations import parse_station_names
from CN12306.train_no import get_train_map_line, get_train_route
from responses import fail, payload


router = APIRouter(tags=["12306"])


@router.get("/trains/{train_code}")
def get_train(train_code: str):
    """查询当日列车时刻表及可获取的车型/担当信息。"""
    normalized_code = train_code.strip().upper()
    if not normalized_code:
        return fail("车次不能为空", status_code=400)
    try:
        result = get_train_route(normalized_code)
    except Exception:
        return fail("查询 12306 车次信息失败", status_code=502)
    if not result:
        return fail(f"未找到车次 {normalized_code} 当日的数据", status_code=404)
    return payload(result)


@router.get("/trains/{train_code}/map-line")
def get_train_map(train_code: str):
    """查询 12306 提供的列车地图线路几何。"""
    normalized_code = train_code.strip().upper()
    if not normalized_code:
        return fail("车次不能为空", status_code=400)
    try:
        result = get_train_map_line(normalized_code)
    except Exception:
        return fail("查询 12306 列车地图线路失败", status_code=502)
    if not result:
        return fail(f"未找到车次 {normalized_code} 的地图线路", status_code=404)
    return payload(result)


@router.get("/stations/list")
def list_all_stations():
    """查询 12306 车站目录。"""
    try:
        stations = parse_station_names()
    except Exception:
        return fail("查询 12306 车站列表失败", status_code=502)
    if not stations:
        return fail("未找到车站数据", status_code=404)
    return payload(stations)
