# 车次查询服务

`spyderserver` 是独立的 Python/FastAPI 服务，集中中转外部服务调用，包括 12306 在线车次信息和高德路径规划。它不管理旅行记录、不连接业务数据库。

## 运行

默认端口为 `8082`，入口为 `main.py`。使用项目配置的 Python 环境安装 `requirements.txt` 后运行：

```powershell
cd spyderserver
python main.py
```

默认健康检查为 `GET /health`。车站信息和车次查询接口以服务 `/docs` 及路由代码为准。

`GET /trains/G123` 通过 12306 当日车次检索及 OTN 时刻表接口获取站序、站名和到发时刻，日期由服务端按 `Asia/Shanghai` 时区确定；微信小程序车次详情接口只用于尽力补充 `train_model`、`train_owner`、`train_runner`，车型补充失败不会影响时刻表。补充字段可能为空；12306 上游未稳定提供站台信息，因此不生成或推断站台号。

`GET /trains/G123/map-line` 使用当日车次内部编号调用 12306 `getTrainMapLine`，返回已转换为 WGS-84 的 GeoJSON `LineString`。无可用地图线时返回 404；调用方可选择自己的铁路网算法作为回退。

`GET /stations/list` 只用于查询车站目录，与列车时刻表查询分开。

## 高德路径规划

高德路径规划模块位于 `amap/`，由 `router.py` 对外提供路由，`service.py` 请求高德网页路线服务并转换路线；公交、驾车、步行、骑行解析器分别放在 `amap/parsers/`。在 `config/amap.json` 中配置浏览器请求 Cookie：

```json
{
  "cookie": "从浏览器开发者工具复制的 Cookie 字符串"
}
```

该文件已加入 `.gitignore`，不会提交。Cookie 失效后，高德可能返回 HTML 页面，需要更新配置中的 Cookie。

`GET /amap/direction/{mode}?origin=经度,纬度&destination=经度,纬度` 支持 `bus`、`car`、`walk`、`ride`，可选参数为 `origin_id`、`destination_id`。响应的 `data` 是包含所有候选方案的 WGS-84 GeoJSON `FeatureCollection`：`properties.routes` 提供各方案摘要，Feature 带 `routeIndex`、`routeCount`；公交路线按步行、公交或地铁分段，公交/地铁段另带 `transitType`、`transitLabel`、`transitInfo`。线路标签尽量从高德上游字段识别，同时保留过滤坐标字段后的线路原始属性。坐标输入顺序为经度、纬度。

示例：`GET /amap/direction/walk?origin=117.198054,39.119351&destination=117.210089,39.135951`。

可通过 `POST /amap/cookie` 更新 Cookie 并立即应用，无需重启服务。请求体为 `{"cookie":"新的完整 Cookie 字符串"}`；接口只返回更新状态，不回显 Cookie。

12306 接口路由集中在 `CN12306/router.py`，上游查询和数据解析继续由同目录下的 `train_no.py`、`stations.py` 提供；`main.py` 只注册各模块路由和系统健康检查。

## 调用边界

旅行页面的在线车次信息和 mapserver 的优先列车地图线路依赖本服务。若 mapserver 无法取得列车地图线路，会独立回退到自己的铁路网络寻路；旅行记录仍可手动维护。查询依赖外部网络和上游服务可用性，不应用作旅行数据的唯一来源。
