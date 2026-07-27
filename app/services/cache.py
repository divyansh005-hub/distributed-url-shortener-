import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Any

from redis.asyncio import Redis
import redis.exceptions

from app.core.config import settings
from app.core.hashing import ConsistentHashRing
from app.db.models import URL

logger = logging.getLogger(__name__)


@dataclass
class CacheMetrics:
    hits: int = 0
    misses: int = 0
    errors: int = 0


class CacheService:
    def __init__(self):
        self.nodes = settings.redis_node_urls
        self.ring = ConsistentHashRing(
            nodes=self.nodes, 
            virtual_nodes=settings.consistent_hash_virtual_nodes
        )
        self.connections: dict[str, Redis] = {}
        self.metrics = CacheMetrics()

    async def connect(self):
        """Initialize Redis connections."""
        for node in self.nodes:
            if node not in self.connections:
                self.connections[node] = Redis.from_url(node, decode_responses=True)

    async def disconnect(self):
        """Close all Redis connections."""
        for conn in self.connections.values():
            await conn.aclose()
        self.connections.clear()

    def _get_connection(self, key: str) -> Optional[Redis]:
        if not self.nodes:
            return None
        node_url = self.ring.get_node(key)
        return self.connections.get(node_url)

    async def get_url(self, short_code: str) -> Optional[dict[str, Any]]:
        conn = self._get_connection(short_code)
        if not conn:
            return None
        try:
            cached_data = await conn.get(short_code)
            if cached_data:
                self.metrics.hits += 1
                return json.loads(cached_data)
            else:
                self.metrics.misses += 1
                return None
        except redis.exceptions.RedisError as e:
            self.metrics.errors += 1
            logger.error(f"Redis GET error: {e}")
            return None

    async def set_url(self, url_model: URL) -> None:
        conn = self._get_connection(url_model.short_code)
        if not conn:
            return

        if url_model.expires_at:
            remaining = (url_model.expires_at - datetime.now(timezone.utc)).total_seconds()
            if remaining <= 0:
                return
            ttl = min(settings.default_cache_ttl, int(remaining))
        else:
            ttl = settings.default_cache_ttl

        payload = {
            "short_code": url_model.short_code,
            "original_url": url_model.original_url,
            "created_at": url_model.created_at.isoformat() if url_model.created_at else None,
            "expires_at": url_model.expires_at.isoformat() if url_model.expires_at else None,
        }

        try:
            await conn.setex(url_model.short_code, ttl, json.dumps(payload))
        except redis.exceptions.RedisError as e:
            self.metrics.errors += 1
            logger.error(f"Redis SET error: {e}")

    async def delete_url(self, short_code: str) -> None:
        conn = self._get_connection(short_code)
        if not conn:
            return
        try:
            await conn.delete(short_code)
        except redis.exceptions.RedisError as e:
            self.metrics.errors += 1
            logger.error(f"Redis DELETE error: {e}")


cache_service = CacheService()
