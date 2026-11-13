from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from CN12306.router import router as train_router
from amap.router import router as amap_router
from responses import payload


app = FastAPI(
    title="Spider Service",
    version="1.0.0",
    description="对外部服务的统一中转接口",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=3600,
)

app.include_router(train_router)
app.include_router(amap_router)


@app.get("/health", tags=["system"])
def health():
    return payload({"status": "ok"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8082, reload=True)
