# 旅行服务

旅行服务管理铁路行程、航班和旅行足迹，关系与空间业务数据存于独立的 PostgreSQL/PostGIS 数据库 `travel`。

## 运行配置

- 默认端口：`8084`
- 启动类：`com.lifelog.travel.TravelServiceApplication`
- 数据库：PostgreSQL/PostGIS `travel`
- 数据库创建脚本：`database/init.sql`（仅在数据库不存在时创建）
- 行政区边界、地理编码和铁路空间数据由前端直接调用 MapServer，地址由 `VITE_MAP_BASE_URL` 配置。前端按车次查询途经站时直接调用 SpiderServer，地址由 `VITE_SPIDER_BASE_URL` 配置。Travel 后端不直接依赖这些服务。

## 服务边界与调用

- 本服务拥有航班、列车、途经站和足迹业务记录，并负责相应 CRUD、里程和导入导出。
- 铁路车票保存在 `train_record`，每张车票通过唯一 `trajectory_id` 关联 `trajectory` 中的铁路线路（`activity_type = 'train'`）；有序途经站名称和坐标单独保存在 `train_waypoint`。中间站不记录到发时刻，GPS 采样点仍只用于普通轨迹。
- mapserver 提供空间检索、地理编码、行政区及铁路空间数据；旅行记录业务归 Travel 服务，铁路网络搜索与路径计算由前端直接调用 MapServer。
- SpiderServer 由前端直接调用，用于在线查询 12306 车次信息；Travel 后端不依赖该服务。
- 足迹关联图片保存对象 URL；Java 服务使用 SeaweedFS S3 API 上传和删除媒体，不保存本机文件路径或媒体 ID。

服务启动时通过 Spring SQL 初始化执行 `src/main/resources/db/schema.sql`，创建当前版本所需的表结构，并幂等添加 `footprint.region_path` JSONB 缓存字段。该字段由前端选点时从 MapServer 获取完整行政区路径，再随足迹记录写入；地区筛选通过该路径名称完成。`region_id` 保留为最细行政区节点 ID 缓存。

航班记录的 `departure_location` 和 `arrival_location` 是 PostGIS `geometry(Point,4326)` 坐标快照，并保存起降机场的 IATA 代码。新增或编辑时，前端从机场目录选中机场并将 ICAO、IATA 和坐标随记录保存；航班查询只读取 `flight_record`，不依赖当前机场目录的位置或启用状态。地图优先使用记录坐标，仅对缺少坐标的旧记录按 ICAO 向 MapServer 回查。已有航班记录的坐标和 IATA 列初始化为空，需要在编辑时重新选择起降机场后保存，才会建立快照。航班 Excel 导入导出包含起降机场代码和经纬度列。

地点分类配置保存在 `src/main/resources/icons/categories.json`，分类选项和图标键由 `GET /travel/icons` 统一提供。足迹分类 SVG 单独保存在同目录；Travel 服务启动时根据分类配置检查图标并重新生成内存 Sprite 缓存，通过 `/travel/icons/sprite.json` 与 `/travel/icons/sprite.png` 提供索引和图集。图标和分类资源公开只读，图标修改后重启 Travel 服务即可刷新。

已有足迹的路径不会自动刷新。需安装 `psycopg2` 后，在 PostgreSQL 和 MapServer 运行时，从 `mapserver` 目录手动执行 `python scripts/backfill_region_path.py` 补齐空路径；行政区数据更新后执行 `python scripts/backfill_region_path.py --all` 按坐标重新反查并刷新全部缓存。数据库连接可通过 `TRAVEL_DB_URL`、`TRAVEL_DB_USERNAME`、`TRAVEL_DB_PASSWORD` 配置，MapServer 地址可通过 `MAP_BASE_URL` 配置。脚本详情见 [MapServer 运维说明](../../mapserver/README.md#行政区缓存维护)。

## 数据交换

铁路数据支持 GeoPackage，航班和足迹支持表格化导入导出；铁路空间图层可在 QGIS 中使用。导入格式、模板、批量操作及接口参数以开发指南和当前接口定义为准。数据库初始化规则见[开发指南](../../docs/开发文档.md)。

铁路线路表结构变更使用一次性迁移脚本 `database/migrations/20261118_merge_railway_routes.sql`，不要将历史迁移反复追加到初始化 SQL。新环境直接使用当前 `src/main/resources/db/schema.sql`。
