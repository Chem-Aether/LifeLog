import uvicorn
import hmac
import os
import time

import psutil
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import airports, catalog, railway, regions, subway, tiles
from app.settings import CORS_HEADERS, CORS_METHODS, CORS_ORIGINS, HOST, PORT
from app.utils.responses import payload


app = FastAPI(
    title="地理底图服务",
    version="1.0.0",
    description="承担系统底图离线服务",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=CORS_METHODS,
    allow_headers=CORS_HEADERS,
    max_age=3600,
)
app.include_router(regions.router)
app.include_router(catalog.router)
app.include_router(airports.router)
app.include_router(railway.router)
app.include_router(subway.router)
app.include_router(tiles.router)

_requests = 0
_last_sample = time.monotonic()
_last_count = 0
_last_cpu = time.process_time()
_cpu_percent = 0.0
_requests_per_second = 0.0


@app.middleware("http")
async def collect_runtime_metrics(request, call_next):
    global _requests
    if request.url.path != "/internal/monitor":
        _requests += 1
    return await call_next(request)


@app.get("/health", tags=["system"])
def health():
    return payload({"status": "ok"})


@app.get("/internal/monitor", tags=["system"], include_in_schema=False)
def monitor(request: Request):
    global _last_sample, _last_count, _last_cpu, _cpu_percent, _requests_per_second
    secret = os.environ.get("AUTH_INTERNAL_SECRET", "lifelog-local-internal-dev")
    if not hmac.compare_digest(request.headers.get("X-Internal-Auth", ""), secret):
        return JSONResponse(status_code=403, content={"detail": "forbidden"})
    now = time.monotonic()
    elapsed = now - _last_sample
    cpu = time.process_time()
    if elapsed >= 1:
        _cpu_percent = max(0.0, min(100.0, (cpu - _last_cpu) / elapsed * 100))
        _requests_per_second = (_requests - _last_count) / elapsed
        _last_sample, _last_count, _last_cpu = now, _requests, cpu
    memory = _resident_memory()
    return {
        "status": "UP",
        "cpuPercent": round(_cpu_percent, 1),
        "memoryBytes": memory,
        "memoryKind": "PROCESS_RSS",
        "requestsPerSecond": round(_requests_per_second, 2),
        "requestCount": _requests,
        "uptimeSeconds": int(time.monotonic() - _started_at),
        "checkedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def _resident_memory():
    return psutil.Process().memory_info().rss


_started_at = time.monotonic()


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
