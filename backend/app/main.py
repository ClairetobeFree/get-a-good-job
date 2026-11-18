from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db
from .routers import analysis, geo, jobs, models, profile


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="求职小助手", lifespan=lifespan)
# 仅本机渲染进程访问：开发期 Vite(5173)，打包后为 file:// (origin: null)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "null"],
    allow_methods=["*"], allow_headers=["*"],
)

for r in (profile.router, jobs.router, models.router, analysis.router, geo.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    return {"ok": True}
