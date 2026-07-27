from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest

from app.core.config import settings
from app.db.models import URL
from app.services.cache import CacheService

@pytest.fixture
def mock_redis():
    with patch("app.services.cache.Redis.from_url") as mock_from_url:
        mock_instance = AsyncMock()
        mock_from_url.return_value = mock_instance
        yield mock_instance

import pytest_asyncio

@pytest_asyncio.fixture
async def cache_service(mock_redis):
    original_nodes = settings.redis_node_urls
    settings.redis_node_urls = ["redis://localhost:6379/0"]
    service = CacheService()
    await service.connect()
    yield service
    await service.disconnect()
    settings.redis_node_urls = original_nodes

@pytest.mark.asyncio
async def test_get_url_miss(cache_service, mock_redis):
    mock_redis.get.return_value = None
    result = await cache_service.get_url("short1")
    assert result is None
    mock_redis.get.assert_called_once_with("short1")
    assert cache_service.metrics.misses == 1

@pytest.mark.asyncio
async def test_get_url_hit(cache_service, mock_redis):
    import json
    mock_redis.get.return_value = json.dumps({"original_url": "https://hit.com"})
    result = await cache_service.get_url("short1")
    assert result["original_url"] == "https://hit.com"
    assert cache_service.metrics.hits == 1

@pytest.mark.asyncio
async def test_set_url_no_expiration(cache_service, mock_redis):
    url_model = URL(short_code="code1", original_url="https://orig.com", expires_at=None)
    await cache_service.set_url(url_model)
    
    args, _ = mock_redis.setex.call_args
    assert args[0] == "code1"
    assert args[1] == settings.default_cache_ttl
    import json
    payload = json.loads(args[2])
    assert payload["original_url"] == "https://orig.com"

@pytest.mark.asyncio
async def test_set_url_with_expiration(cache_service, mock_redis):
    future = datetime.now(timezone.utc) + timedelta(seconds=100)
    url_model = URL(short_code="code2", original_url="https://orig.com", expires_at=future)
    await cache_service.set_url(url_model)
    args, _ = mock_redis.setex.call_args
    assert args[0] == "code2"
    assert 95 <= args[1] <= 100
    import json
    payload = json.loads(args[2])
    assert payload["original_url"] == "https://orig.com"

@pytest.mark.asyncio
async def test_set_url_already_expired(cache_service, mock_redis):
    past = datetime.now(timezone.utc) - timedelta(seconds=100)
    url_model = URL(short_code="code3", original_url="https://orig.com", expires_at=past)
    await cache_service.set_url(url_model)
    mock_redis.setex.assert_not_called()
