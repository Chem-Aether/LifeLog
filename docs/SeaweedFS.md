## 架构

日记和旅行 Java 服务负责业务记录及媒体上传、删除；SeaweedFS 通过 S3 接口保存文件；数据库只存对象相对路径；前端从 `VITE_MEDIA_BASE_URL` 读取访问地址。服务之间没有互相查询业务数据，但 Java 仍依赖 S3 协议和配置，这是必要的存储依赖。SeaweedFS 内部由 Master 管卷位置，Volume 存文件内容，Filer 管路径和文件元数据，S3 网关提供兼容接口。[SeaweedFS 架构说明](https://github.com/seaweedfs/seaweedfs/blob/master/README.md?plain=1)

日记和旅行页面的图片列表使用 Filer 的图片缩放能力，原图继续经 S3 地址访问。前端分别通过 `VITE_MEDIA_THUMB_BASE_URL`（Filer，默认 `http://127.0.0.1:8888`）和 `VITE_MEDIA_BASE_URL`（S3，默认 `http://127.0.0.1:8333`）配置；Filer 中 S3 bucket 的路径为 `/buckets/{bucket}/{object-key}`。点击缩略图预览时使用原图地址。SeaweedFS 的 Filer REST API 支持通过 `width`、`height` 和 `mode=fit` 查询参数缩放图片：[REST API](https://github.com/seaweedfs/seaweedfs/blob/master/REST_API.md)。

你安装的是 `4.48 enterprise`。目前运行的是 `weed mini` 单机模式，数据持久化在 `D:\Database\SeaweedFS\data`。这个模式适合开发和家庭单机使用，不提供多节点高可用。

**常用入口**

| 地址 | 用途 |
| --- | --- |
| `http://127.0.0.1:9333` | Master 状态和卷信息 |
| `http://127.0.0.1:8888` | Filer 文件管理界面 |
| `http://127.0.0.1:8333` | S3 接口，不是管理网页 |
| `http://127.0.0.1:23646` | SeaweedFS Admin UI |

**启动和停止**

在 Windows 命令提示符（`cmd.exe`）中前台启动，窗口里按 `Ctrl+C` 停止：

```bat
"D:\Database\SeaweedFS\weed.exe" mini -dir="D:\Database\SeaweedFS\data" -ip=127.0.0.1 -ip.bind=127.0.0.1 -bucket=lifelog-media -webdav=false -admin.ui=true
```

启动后，Admin UI 位于 `http://127.0.0.1:23646`。如需自动打开管理页，可在另一个 `cmd` 窗口执行：

```bat
start "" "http://127.0.0.1:23646"
```

**查看状态和桶**

查看 SeaweedFS 监听端口及进程号：

```bat
netstat -ano | findstr LISTENING | findstr ":8333 :8888 :9333 :9340 :23646"
```

端口对应关系：`8333` 是 S3，`8888` 是 Filer，`9333` 是 Master，`9340` 是 Volume，`23646` 是 Admin UI。查看某个 PID 对应的进程：

```bat
tasklist /FI "PID eq 1234"
```

将 `1234` 替换为上一步查到的 PID。检查 S3 端口是否可连接：

```bat
curl.exe -sS -o NUL -w "HTTP %{http_code}\n" http://127.0.0.1:8333
```

HTTP 返回码即使是 `403` 也表示服务已响应。

进入 SeaweedFS 管理命令行：

```bat
"D:\Database\SeaweedFS\weed.exe" shell -master=127.0.0.1:9333 -filer=127.0.0.1:8888
```

进入后输入：

```text
help
volume.list
s3.bucket.list
```

`volume.list` 查看卷和占用情况，`s3.bucket.list` 查看桶。SeaweedFS 官方 shell 也提供 `volume.list` 等拓扑管理命令。[命令实现](https://github.com/seaweedfs/seaweedfs/blob/master/weed/shell/command_volume_list.go)

不要手动删除数据目录里的 `.dat`、`.idx` 等文件，也不要把它们当成普通图片文件改名。SeaweedFS 维护文件内容和索引的对应关系，日常管理用 Filer 或 S3 工具。

**备份要点**

完整备份需要同时备份 PostgreSQL 和整个 SeaweedFS 数据目录。最简单的单机做法是先停止 SeaweedFS，再复制 `D:\Database\SeaweedFS\data` 到另一块磁盘；数据库另用 `pg_dump` 备份。恢复时两部分都要恢复，因为数据库里的媒体相对路径需要对应的对象文件仍然存在。

**手机访问提醒**

目前绑定地址是 `127.0.0.1`，只有这台电脑能访问，手机不能通过这个地址读图。要让家庭局域网设备访问，需要把服务绑定到电脑的局域网地址，并把 `VITE_MEDIA_BASE_URL` 改成类似 `http://192.168.1.20:8333`，同时在 Windows 防火墙中仅允许家庭网络访问 8333 端口。

另一个重要点是当前 Java 服务设置了公开读取策略。任何能访问 SeaweedFS 且知道媒体路径的人都能读取文件，所以不要把 8333 直接暴露到公网；如果需要媒体私密性，之后应改成签名访问或由后端鉴权转发。


## 运维命令

下面这些命令按你现在的配置编写，数据目录是 `D:\Database\SeaweedFS\data`。启动前先查状态，避免重复启动。所有命令在 `cmd.exe` 中执行。

**查看状态**

```bat
netstat -ano | findstr LISTENING | findstr ":8333 :8888 :9333 :9340 :23646"
```

**后台启动并打开管理 UI**

```bat
start "SeaweedFS" /min "D:\Database\SeaweedFS\weed.exe" mini -dir="D:\Database\SeaweedFS\data" -ip=127.0.0.1 -ip.bind=127.0.0.1 -bucket=lifelog-media -webdav=false -admin.ui=true
timeout /t 5 /nobreak >NUL
start "" "http://127.0.0.1:23646"
```

`start /min` 会最小化启动进程窗口，不会隐藏或关闭它。若管理页尚未加载完成，稍等片刻后手动执行 `start "" "http://127.0.0.1:23646"` 即可。

**关闭后台进程**

先用 `netstat` 找到 SeaweedFS 端口对应的 PID，并用 `tasklist` 确认进程名为 `weed.exe`，然后将示例中的 `1234` 换成实际 PID：

```bat
tasklist /FI "PID eq 1234"
taskkill /PID 1234 /T
```

如果是在当前 `cmd` 窗口前台运行，直接按 `Ctrl+C` 关闭。

**重启**

先执行上面的关闭命令，确认端口释放后，再执行后台启动命令。

**查看桶和卷**

```bat
"D:\Database\SeaweedFS\weed.exe" shell -master=127.0.0.1:9333 -filer=127.0.0.1:8888
```

进入命令行后输入：

```text
s3.bucket.list
volume.list
help
```

不要删除 `D:\Database\SeaweedFS\data` 来关闭服务。该目录保存对象数据和索引，删除它会导致媒体丢失。
