# 地图服务

地图服务是独立的 Python/FastAPI 空间数据服务。它通过 HTTP 向前端和旅行服务提供地图瓦片、地理检索及空间数据，不拥有账单、旅行或用户业务记录。

## 职责和数据

服务运行配置位于 `config/application.json`，可用环境变量覆盖。空间数据按用途分开维护：

| 数据文件 | 内容 | 主要使用方 |
| --- | --- | --- |
| `data/world.pmtiles`、`data/china.pmtiles` | 矢量地图瓦片 | 前端底图 |
| `data/boundaries.gpkg` | 行政区树节点及边界 | 地区识别、范围显示 |
| `data/railway.gpkg` | OSM 铁路车站、保留节点拓扑的轨道边、节点及铁路关系 | 车站搜索、铁路寻路、QGIS 检查和编辑 |
| `data/subway.gpkg` | 全国地铁线路、站点、区间轨迹及逻辑换乘 | 地图叠加显示 |
| `data/airports.gpkg` | 机场点数据 | 航班机场识别 |
| `data/poi.gpkg` | POI 主表、全文索引和空间索引 | 地点搜索 |

POI 主表字段为 `poi_id`、`name`、`name_zh`、`aliases`、`geom`、`address`、`category`、`properties`、`source`。`aliases` 和 `properties` 均为 JSON；`geom` 是唯一坐标来源。`properties` 仅保存有用的扩展标签，不保存二级分类、联系方式、百科信息或排序分数。

地图数据不放在业务 PostgreSQL 数据库内。新增或替换地图数据时，遵照对应导入工具和配置更新；不要删除尚未确认可重建的数据文件。原始导入数据位于 `data/source/`（若存在），只在重建数据时需要。

## 安装与启动

要求 Python 3.11 或兼容版本：

```powershell
cd mapserver
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

默认地址为 `http://127.0.0.1:8765`，接口文档为 `/docs`。常用配置包括 `MAP_HOST`、`MAP_PORT`、`MAP_DATA_DIR`、`MAP_CONFIG`、`SPYDERSERVER_BASE_URL`，以及各数据文件路径环境变量；完整配置以 `config/application.json` 和 `app/settings.py` 为准。

从全国 OSM PBF 构建铁路寻路 GeoPackage：

```powershell
python scripts/extract_railway_routing.py --pbf data/source/osm/china-260919.osm.pbf
```

脚本会显示实时对象处理进度。生成文件包含可在 QGIS 中查看/编辑的 `railway_edges`、`railway_nodes`、`railway_stations` 图层，以及铁路关系属性表。新文件完整生成后才会替换目标文件；可通过 `MAP_RAILWAY_ROUTING` 修改寻路数据位置。

## 行政区缓存维护

足迹行政区路径缓存由 Travel 服务持有；此脚本由 MapServer 调用行政区反查接口，并直接更新 Travel 数据库。补齐空缓存时，在 PostgreSQL 和 MapServer 运行期间，从 `mapserver` 目录执行：

```powershell
python -m pip install psycopg2-binary
python scripts/boundaries/backfill_region_path.py
```

该脚本会按坐标刷新全部足迹缓存，并重新计算轨迹途经地区，最后在一个事务中重建 `lit_region` 点亮表。连接配置通过 `TRAVEL_DB_URL`、`TRAVEL_DB_USERNAME`、`TRAVEL_DB_PASSWORD` 设置；MapServer 地址可通过 `MAP_BASE_URL` 覆盖。默认数据库为 `travel`，默认服务地址为 `http://127.0.0.1:8765`。

## 接口范围

主要接口包括 `/api/tiles`、`/api/regions`（`/reverse`、`/reverse/batch`、`/search`、`/{node_id}`、`/boundaries`、`/paths`、`POST /route-intersections`）。`POST /api/regions/route-intersections` 接收最多 50 条带 GeoJSON LineString/MultiLineString 的路线，按来源路线返回相交的叶子行政区及完整路径。旅行前端仅在新增或修改路线时调用该接口，并将路径随路线数据提交给 Travel；Travel 在同一事务中更新路线和点亮表。地图展示直接读取点亮表，不在加载时扫描或计算路线。行政区详情、搜索和经纬度反查统一返回祖先到目标节点的 `path` 数组。其他接口包括 `/api/pois`、`/api/airports`、`/api/railway` 和 `/api/subway`。地铁叠加接口为 `GET /api/subway/lines`（支持城市和线路关键词筛选）及 `GET /api/subway/geojson`；GeoJSON 接口支持 `layer=routes|stations|all`、`city`、`line_id` 和 `bbox=min_lon,min_lat,max_lon,max_lat`。现有 `/api/tiles/{z}/{x}/{y}.mvt` 也会在底图瓦片中附加 `subway_route`、`subway_station` 两个 MVT 图层，可由前端用同一个 MapLibre vector source 渲染。线路从 zoom 6 起提供，站点从 zoom 10 起提供；按瓦片范围查询，并使用现有瓦片缓存。地铁接口只提供展示数据，当前不执行寻路。铁路轨迹采样在提供车次号和日期时先通过独立 integration 向 spyderserver 请求 12306 实际地图线；不可用时再运行 mapserver 自己的 OSM 铁路寻路。两个服务仅通过 HTTP 数据契约交互，不共享代码或内部模型。mapserver 不负责车票、航班、足迹的 CRUD；这些记录属于 `travel` 模块。

更新 Python 路由代码后必须重启 mapserver 进程。确认当前运行实例已加载途经地接口，可访问 `http://127.0.0.1:8765/openapi.json` 并检查是否包含 `/api/regions/route-intersections` 的 `post` 操作；若不存在，当前进程仍运行旧代码。

地图叠加请求示例：`GET /api/subway/geojson?city=南京&layer=all`；只请求当前视窗范围时可附加 `bbox=118.5,31.5,119.2,32.3`，或通过 `line_id` 指定单条线路。线路样式可用要素属性 `color` 设置，车站要素的 `name` 可用于标注。

## 数据来源与署名

部分底图及 POI 数据来源于 OpenStreetMap。再分发时遵守相应数据许可并保留 OpenStreetMap 署名。具体来源、许可和更新时间应与随数据提供的说明一并维护。
