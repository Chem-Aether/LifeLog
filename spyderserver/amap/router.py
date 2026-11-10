from fastapi import APIRouter, Query
from pydantic import BaseModel

from amap.service import AmapError, plan_route, update_cookie
from responses import fail, payload


router = APIRouter(prefix="/amap", tags=["amap"])


class CookieUpdate(BaseModel):
    cookie: str


@router.get("/direction/{mode}")
def get_direction(
    mode: str,
    origin: str = Query(description="起点经纬度，格式 longitude,latitude"),
    destination: str = Query(description="终点经纬度，格式 longitude,latitude"),
    origin_id: str | None = Query(default=None, description="可选起点 POI ID"),
    destination_id: str | None = Query(default=None, description="可选终点 POI ID"),
):
    """代理高德公交、驾车、步行或骑行路径规划，返回所有候选路线的 WGS-84 GeoJSON。"""
    try:
        result = plan_route(
            mode,
            origin.split(","),
            destination.split(","),
            origin_id=origin_id,
            destination_id=destination_id,
        )
    except AmapError as exc:
        message = str(exc)
        client_error = "仅支持" in message or "坐标" in message
        return fail(message, status_code=400 if client_error else 502)
    return payload(result)


@router.post("/cookie")
def refresh_cookie(body: CookieUpdate):
    """保存并立即应用新的高德 Cookie；不会在响应中回显 Cookie。"""
    try:
        update_cookie(body.cookie)
    except AmapError as exc:
        message = str(exc)
        status_code = 400 if "非空" in message else 500
        return fail(message, status_code=status_code)
    return payload({"updated": True}, "Cookie 已更新并立即生效")
