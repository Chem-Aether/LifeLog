import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@app.get("/health", tags=["system"])
def health():
    return payload({"status": "ok"})


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
