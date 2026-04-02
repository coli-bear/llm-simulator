from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router
from app.core.exception_handlers import register_exception_handlers

app = FastAPI(
    title="Infra Simulation Engine",
    description="배포 전 인프라 구성의 성능·비용·리스크를 예측하고 최적 구성을 추천하는 시뮬레이션 플랫폼",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok"}
