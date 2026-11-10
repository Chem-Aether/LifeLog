import hashlib

from fastapi import APIRouter, HTTPException, Path, Request, Response

from ..settings import DATA_DIR, SUBWAY_PATH, TILE_CACHE_SIZE, TILE_MAX_ZOOM, TILE_MIN_ZOOM, load_tile_sources
from ..tiles.registry import TileSourceRegistry
from ..tiles.service import TileService
from ..utils.responses import payload


router = APIRouter(prefix="/api", tags=["tiles"])
registry = TileSourceRegistry(load_tile_sources, DATA_DIR)
service = TileService(registry, SUBWAY_PATH, TILE_CACHE_SIZE)


@router.get("/tiles/tilejson.json", summary="获取 TileJSON 配置")
def tilejson(request: Request):
    base = str(request.base_url).rstrip("/")
    vector_layers, layer_ids = [], set()
    for source in registry.sources:
        for layer in source.metadata.get("vector_layers", []):
            if isinstance(layer, dict) and layer.get("id") and layer["id"] not in layer_ids:
                vector_layers.append(layer)
                layer_ids.add(layer["id"])
    vector_layers.extend([
        {"id": "subway_route", "fields": {
            "id": "String", "line_id": "String", "line_name": "String", "city": "String",
            "color": "String", "src_id": "String", "dst_id": "String", "distance": "Number",
        }},
        {"id": "subway_station", "fields": {
            "id": "String", "name": "String", "line_id": "String", "line_name": "String",
            "city": "String", "color": "String", "sequence": "Number",
            "icon_id": "String", "has_icon": "Number",
        }},
    ])
    return {
        "tilejson": "3.0.0",
        "name": "EastBill unified basemap",
        "scheme": "xyz",
        "tiles": [f"{base}/api/tiles/{{z}}/{{x}}/{{y}}.mvt"],
        "minzoom": TILE_MIN_ZOOM,
        "maxzoom": TILE_MAX_ZOOM,
        "bounds": [-180, -85.051129, 180, 85.051129],
        "attribution": "© OpenStreetMap contributors",
        "vector_layers": vector_layers,
    }


@router.get("/tiles/{z}/{x}/{y}.mvt", summary="获取矢量瓦片")
def vector_tile(
    request: Request,
    z: int = Path(description="瓦片缩放级别，支持 0–22"),
    x: int = Path(description="瓦片横坐标，范围取决于缩放级别 z"),
    y: int = Path(description="瓦片纵坐标，范围取决于缩放级别 z"),
):
    if z < 0 or z > 22 or x < 0 or y < 0 or x >= (1 << z) or y >= (1 << z):
        raise HTTPException(400, "Invalid tile coordinate")
    result = service.get(z, x, y)
    if result is None:
        return Response(status_code=204)
    content, source_id, overzoomed = result
    etag = f'"{hashlib.sha256(content).hexdigest()}"'
    headers = {
        "Content-Encoding": "gzip",
        "Cache-Control": "no-cache, must-revalidate",
        "ETag": etag,
        "X-Map-Source": source_id,
        "X-Map-Overzoom": str(overzoomed).lower(),
    }
    if etag in {value.strip() for value in request.headers.get("if-none-match", "").split(",")}:
        return Response(status_code=304, headers=headers)
    return Response(content, media_type="application/vnd.mapbox-vector-tile", headers=headers)


@router.get("/maps/catalog", summary="获取地图源目录")
def map_catalog():
    return payload(registry.catalog())


@router.get("/maps/status", summary="获取地图源状态")
def map_status():
    return payload({"sources": registry.catalog(), "cache": service.get.cache_info()._asdict()})


@router.post("/admin/maps/reload", summary="重新加载地图源配置")
def reload_maps():
    service.reload()
    return payload({"sources": registry.catalog()})
