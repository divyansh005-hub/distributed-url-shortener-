from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import URL


from app.db.database import async_session_maker

@pytest_asyncio.fixture(autouse=True)
async def cleanup_db():
    # Setup
    yield
    # Teardown
    async with async_session_maker() as session:
        await session.execute(delete(URL))
        await session.commit()


@pytest.mark.asyncio
async def test_create_valid_url(client: AsyncClient):
    response = await client.post("/api/v1/urls", json={"url": "https://google.com"})
    assert response.status_code == 201
    data = response.json()
    assert "short_code" in data
    assert "short_url" in data
    assert data["original_url"] == "https://google.com/"
    assert data["expires_at"] is None


@pytest.mark.asyncio
async def test_create_invalid_url(client: AsyncClient):
    response = await client.post("/api/v1/urls", json={"url": "not-a-url"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_with_positive_expiration(client: AsyncClient):
    response = await client.post("/api/v1/urls", json={"url": "https://google.com", "expires_in_seconds": 3600})
    assert response.status_code == 201
    data = response.json()
    assert data["expires_at"] is not None


@pytest.mark.asyncio
async def test_create_with_invalid_expiration(client: AsyncClient):
    response = await client.post("/api/v1/urls", json={"url": "https://google.com", "expires_in_seconds": -10})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_redirect_success(client: AsyncClient):
    create_resp = await client.post("/api/v1/urls", json={"url": "https://example.com"})
    short_code = create_resp.json()["short_code"]

    redirect_resp = await client.get(f"/{short_code}", follow_redirects=False)
    assert redirect_resp.status_code == 307
    assert redirect_resp.headers["location"] == "https://example.com/"


@pytest.mark.asyncio
async def test_redirect_unknown_code(client: AsyncClient):
    response = await client.get("/unknown123", follow_redirects=False)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_redirect_expired_url(client: AsyncClient):
    from datetime import datetime, timedelta, timezone
    from app.db.database import async_session_maker
    
    db_url = URL(
        short_code="expiredx",
        original_url="https://example.com",
        expires_at=datetime.now(timezone.utc) - timedelta(seconds=10)
    )
    async with async_session_maker() as session:
        session.add(db_url)
        await session.commit()

    response = await client.get("/expiredx", follow_redirects=False)
    assert response.status_code == 410


@pytest.mark.asyncio
async def test_collision_retry_behavior(client: AsyncClient):
    with patch("app.services.shortener.generate_short_code", side_effect=["collideme", "collideme", "success123"]):
        resp1 = await client.post("/api/v1/urls", json={"url": "https://first.com"})
        assert resp1.status_code == 201
        assert resp1.json()["short_code"] == "collideme"

        resp2 = await client.post("/api/v1/urls", json={"url": "https://second.com"})
        assert resp2.status_code == 201
        assert resp2.json()["short_code"] == "success123"


@pytest.mark.asyncio
async def test_collision_exhaustion_behavior(client: AsyncClient):
    with patch("app.services.shortener.generate_short_code", return_value="samecode"):
        await client.post("/api/v1/urls", json={"url": "https://first.com"})
        
        resp = await client.post("/api/v1/urls", json={"url": "https://second.com"})
        assert resp.status_code == 503
        assert "Failed to generate" in resp.json()["detail"]

@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
