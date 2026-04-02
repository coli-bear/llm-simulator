from fastapi import APIRouter

from app.api.v1.profiles.workloads import router as workloads_router
from app.api.v1.profiles.models import router as models_router
from app.api.v1.profiles.infra import router as infra_router
from app.api.v1.profiles.policies import router as policies_router
from app.api.v1.scenarios import router as scenarios_router
from app.api.v1.benchmarks import router as benchmarks_router
from app.api.v1.simulations import router as simulations_router
from app.api.v1.comparisons import router as comparisons_router
from app.api.v1.dashboard import router as dashboard_router

router = APIRouter()

router.include_router(dashboard_router)
router.include_router(workloads_router)
router.include_router(models_router)
router.include_router(infra_router)
router.include_router(policies_router)
router.include_router(scenarios_router)
router.include_router(simulations_router)
router.include_router(benchmarks_router)
router.include_router(comparisons_router)


@router.get("/ping")
async def ping():
    return {"message": "pong"}
