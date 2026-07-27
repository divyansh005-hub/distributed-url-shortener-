import uuid
import logging
from datetime import datetime, timezone
import hashlib
from fastapi import Request

from app.services.cache import cache_service
import redis.exceptions

logger = logging.getLogger(__name__)

class AnalyticsService:
    STREAM_KEY = "analytics_stream"

    @classmethod
    async def publish_click_event(
        cls, 
        short_code: str, 
        request: Request,
    ) -> None:
        """Publish a click event to the Redis Stream."""
        event_id = str(uuid.uuid4())
        clicked_at = datetime.now(timezone.utc).isoformat()
        
        # Extract IP and hash it
        client_ip = request.client.host if request.client else "unknown"
        ip_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()

        # Extract headers
        user_agent = request.headers.get("user-agent", "")
        referrer = request.headers.get("referer", "")

        event_data = {
            "event_id": event_id,
            "short_code": short_code,
            "clicked_at": clicked_at,
            "ip_hash": ip_hash,
            "user_agent": user_agent,
            "referrer": referrer,
        }

        conn = cache_service._get_connection(cls.STREAM_KEY)
        if not conn:
            return

        try:
            # maxlen=100000 to prevent unbounded growth in case workers are down
            await conn.xadd(cls.STREAM_KEY, event_data, maxlen=100000, approximate=True)
        except redis.exceptions.RedisError as e:
            logger.error(f"Failed to publish click event to Redis Stream: {e}")

analytics_service = AnalyticsService()
