# SeaweedFS

## 架构与地址

日记和旅行 Java 服务通过 S3 接口上传、删除文件，PostgreSQL 只保存对象相对路径。前端从 `VITE_MEDIA_BASE_URL` 读取原图地址；缩略图经 Filer 读取。SeaweedFS 的 Master 管理卷位置，Volume 保存文件，Filer 管理路径和元数据，S3 网关提供兼容接口。[SeaweedFS 架构说明](https://github.com/seaweedfs/seaweedfs/blob/master/README.md?plain=1)

目前使用 `weed mini` 单机模式。Windows 数据目录是 `D:\Database\SeaweedFS\data`；该目录需持久保留，不能用于关闭服务或随意清理。

| 地址 | 用途 |
| --- | --- |
| `http://127.0.0.1:9333` | Master |
| `http://127.0.0.1:8888` | Filer |
| `http://127.0.0.1:8333` | S3 接口，不是管理网页 |
| `http://127.0.0.1:23646` | Admin 端口；当前安装版本访问 `/` 曾返回 404，不能据此判断 SeaweedFS 未启动 |

Windows 当前绑定 `127.0.0.1`，仅本机可访问。要让手机通过局域网读图，需要改为电脑的局域网地址，并设置前端 `VITE_MEDIA_BASE_URL` 和防火墙规则。不要将 S3 端口直接暴露到公网。

图片缩略图使用 Filer 的图片缩放参数，原图仍走 S3 地址。Filer 中 bucket 路径为 `/buckets/{bucket}/{object-key}`；REST API 支持 `width`、`height`、`mode=fit`：[Filer REST API](https://github.com/seaweedfs/seaweedfs/blob/master/REST_API.md)。

## Windows 后台启动

在 `cmd.exe` 粘贴下面这一条。它会隐藏启动 `weed.exe`、记录 PID 和日志，并尝试打开 Admin 地址。当前版本若该地址仍显示 404，存储服务本身仍可正常使用。

```bat
powershell -NoProfile -ExecutionPolicy Bypass -Command "$p=Start-Process -FilePath 'D:\Database\SeaweedFS\weed.exe' -ArgumentList 'mini -dir=D:\Database\SeaweedFS\data -ip=127.0.0.1 -ip.bind=127.0.0.1 -bucket=lifelog-media -webdav=false -admin.ui=true' -WorkingDirectory 'D:\Database\SeaweedFS' -WindowStyle Hidden -RedirectStandardOutput 'D:\Database\SeaweedFS\seaweedfs.log' -RedirectStandardError 'D:\Database\SeaweedFS\seaweedfs-error.log' -PassThru; Set-Content 'D:\Database\SeaweedFS\weed.pid' $p.Id; Start-Sleep 5; Start-Process 'http://127.0.0.1:23646'"
```

关闭时先确认 PID 对应的确实是 SeaweedFS：

```bat
netstat -ano | findstr LISTENING | findstr ":8333 :8888 :9333 :9340 :23646"
tasklist /FI "PID eq 1234"
taskkill /PID 1234 /T
```

将 `1234` 替换为 `netstat` 查到且由 `tasklist` 确认为 `weed.exe` 的 PID。前台运行时则在其窗口按 `Ctrl+C`。

## Linux 后台启动

把 Linux 版可执行文件放在 `$HOME/SeaweedFS/weed` 并确保有执行权限。将下面整行粘贴到 Bash；数据和日志都保存在用户目录，进程脱离当前终端运行：

```bash
mkdir -p "$HOME/SeaweedFS/data" "$HOME/SeaweedFS/logs"; nohup "$HOME/SeaweedFS/weed" mini -dir="$HOME/SeaweedFS/data" -ip=127.0.0.1 -ip.bind=127.0.0.1 -bucket=lifelog-media -webdav=false -admin.ui=true > "$HOME/SeaweedFS/logs/seaweedfs.log" 2>&1 < /dev/null & echo $! > "$HOME/SeaweedFS/weed.pid"
```

查看运行状态和日志：

```bash
ps -p "$(cat "$HOME/SeaweedFS/weed.pid")" -o pid=,args=
tail -f "$HOME/SeaweedFS/logs/seaweedfs.log"
```

关闭后台进程：

```bash
kill "$(cat "$HOME/SeaweedFS/weed.pid")"; rm -f "$HOME/SeaweedFS/weed.pid"
```

以上命令是手动后台启动，不会在操作系统重启后自动运行。若 Linux 服务器需要开机自启，应配置 `systemd` 服务；Windows 则配置任务计划程序。

## 状态与管理

Windows 查看监听端口和进程：

```bat
netstat -ano | findstr LISTENING | findstr ":8333 :8888 :9333 :9340 :23646"
tasklist /FI "PID eq 1234"
curl.exe -sS -o NUL -w "HTTP %{http_code}\n" http://127.0.0.1:8333
```

S3 根地址返回 `403` 也表示端口有响应。也可进入 SeaweedFS shell 查看桶和卷：

```bat
"D:\Database\SeaweedFS\weed.exe" shell -master=127.0.0.1:9333 -filer=127.0.0.1:8888
```

进入后执行：

```text
s3.bucket.list
volume.list
help
```

不要手动删除数据目录中的 `.dat`、`.idx` 等文件。完整备份时先停止 SeaweedFS，再复制整个数据目录；PostgreSQL 另用 `pg_dump` 备份。恢复时需同时恢复数据库和对应对象数据。
