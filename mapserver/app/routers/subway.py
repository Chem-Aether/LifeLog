import hashlib

from fastapi import APIRouter, HTTPException, Query, Request, Response

from ..services import subway as subway_service
from ..services.subway_sprite import sprite_assets
from ..settings import SUBWAY_PATH
from ..utils.responses import geojson, payload


router = APIRouter(prefix="/api/subway", tags=["subway"])


def _sprite_response(index: int, if_none_match: str | None = None):
    try:
        sprite_json, sprite_png = sprite_assets(SUBWAY_PATH)
    except (FileNotFoundError, ImportError) as exc:
        raise HTTPException(503, str(exc)) from exc
    content = (sprite_json, sprite_png)[index]
    media_type = ("application/json", "image/png")[index]
    etag = f'"{hashlib.sha256(content).hexdigest()}"'
    headers = {"Cache-Control": "no-cache, must-revalidate", "ETag": etag}
    if if_none_match and etag in {value.strip() for value in if_none_match.split(",")}:
        return Response(status_code=304, headers=headers)
    return Response(content, media_type=media_type, headers=headers)


@router.get("/sprite.json", summary="获取地铁图标 Sprite 索引")
@router.get("/sprite@2x.json", include_in_schema=False)
def sprite_index(request: Request):
    return _sprite_response(0, request.headers.get("if-none-match"))


@router.get("/sprite.png", summary="获取地铁图标 Sprite 图集")
@router.get("/sprite@2x.png", include_in_schema=False)
def sprite_image(request: Request):
    return _sprite_response(1, request.headers.get("if-none-match"))


@router.get("/lines", summary="查询地铁线路及样式信息")
def lines(
    city: str | None = Query(None, description="城市名称，例如南京"),
    keyword: str | None = Query(None, description="线路名称关键词"),
    limit: int = Query(500, ge=1, le=1000, description="最多返回线路数"),
):
    try:
        return payload(subway_service.lines(city, keyword, limit))
    except FileNotFoundError as exc:
        raise HTTPException(503, str(exc)) from exc


@router.get("/geojson", summary="获取可叠加显示的地铁线路和站点 GeoJSON")
def geojson_layer(
    layer: str = Query("all", pattern="^(all|routes|stations)$", description="all、routes 或 stations"),
    city: str | None = Query(None, description="城市名称，例如南京"),
    line_id: str | None = Query(None, description="总库线路 ID，例如 001"),
    bbox: str | None = Query(None, description="可选范围，min_lon,min_lat,max_lon,max_lat"),
    limit: int = Query(20_000, ge=1, le=20_000, description="最多返回的要素数"),
):
    parsed_bbox = None
    if bbox:
        try:
            parsed_bbox = [float(value.strip()) for value in bbox.split(",")]
            if len(parsed_bbox) != 4:
                raise ValueError("bbox must contain four comma-separated coordinates")
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
    try:
        result = subway_service.geojson(layer, city, line_id, parsed_bbox, limit)
        return geojson(result)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(503, str(exc)) from exc
