from fastapi import APIRouter
from app.services.metrics import get_system_metrics

router = APIRouter()

@router.get("/metrics", tags=["Metrics"])
async def metrics_endpoint():
    return await get_system_metrics()
