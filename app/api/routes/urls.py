from datetime import datetime, timezone
from urllib.parse import urljoin

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.database import get_db
from app.schemas.url import URLCreate, URLResponse
from app.services.shortener import ShortCodeGenerationError, create_url, get_url_by_short_code

router = APIRouter()


def _build_url_response(url_model) -> URLResponse:
    # Build full short URL dynamically based on current configuration
    short_url = f"{settings.base_url.rstrip('/')}/{url_model.short_code}"
    return URLResponse(
        short_code=url_model.short_code,
        short_url=short_url,
        original_url=url_model.original_url,
        created_at=url_model.created_at,
        expires_at=url_model.expires_at,
    )


from typing import Optional
from app.api.deps import get_optional_current_user
from app.db.models import User
from app.services.rate_limiter import RateLimiter

@router.post("/api/v1/urls", response_model=URLResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RateLimiter(requests=20, window=60))])
async def create_short_url(
    url_data: URLCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    try:
        owner_id = current_user.id if current_user else None
        url_model = await create_url(db, url_data, owner_id)
        return _build_url_response(url_model)
    except ShortCodeGenerationError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )


from app.services.cache import cache_service
from app.services.analytics import analytics_service

@router.get("/{short_code}")
async def redirect_to_url(short_code: str, request: Request, db: AsyncSession = Depends(get_db)):
    # Publish directly to Redis Streams
    await analytics_service.publish_click_event(short_code, request)

    cached_data = await cache_service.get_url(short_code)
    if cached_data:
        return RedirectResponse(url=cached_data["original_url"], status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    url_model = await get_url_by_short_code(db, short_code)
    
    if not url_model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="URL not found")
        
    if url_model.expires_at and url_model.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="URL has expired")
        
    await cache_service.set_url(url_model)
        
    return RedirectResponse(url=url_model.original_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
