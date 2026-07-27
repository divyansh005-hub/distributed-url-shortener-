import asyncio
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.urls import router as urls_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.auth import router as auth_router
from app.websocket.routes import router as websocket_router
from app.websocket.manager import listen_for_redis_updates
from app.core.config import settings
from app.db.database import get_db
from app.services.cache import cache_service

@asynccontextmanager
async def lifespan(app: FastAPI):
    await cache_service.connect()
    # Start the pubsub listener
    pubsub_task = asyncio.create_task(listen_for_redis_updates())
    yield
    pubsub_task.cancel()
    await cache_service.disconnect()

from app.core.logging import StructuredLoggingMiddleware

app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(StructuredLoggingMiddleware)

@app.get("/health", tags=["Health"])
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "error", "database": "disconnected", "details": str(e)}

@app.get("/ready", tags=["Health"])
async def readiness_check(db: AsyncSession = Depends(get_db)):
    db_ok = False
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass
        
    redis_client = cache_service._get_connection("readiness")
    redis_ok = False
    if redis_client:
        try:
            await redis_client.ping()
            redis_ok = True
        except Exception:
            pass
            
    if db_ok and redis_ok:
        return {"status": "ready"}
    
    from fastapi import HTTPException
    raise HTTPException(status_code=503, detail="Service not ready")

app.include_router(urls_router)
app.include_router(websocket_router)
app.include_router(metrics_router)
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])
