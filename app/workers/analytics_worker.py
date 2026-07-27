import asyncio
import logging
import uuid
import json
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
import redis.exceptions

from app.db.database import async_session_maker
from app.services.cache import cache_service
from app.services.analytics import AnalyticsService
from app.db.models import ClickEvent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STREAM_KEY = AnalyticsService.STREAM_KEY
DLQ_STREAM_KEY = "analytics_dead_letter"
GROUP_NAME = "analytics_group"
CONSUMER_NAME = f"worker-{uuid.uuid4()}"
MAX_RETRIES = 3

def parse_user_agent(ua_string: str):
    browser, os_name, device = "Unknown", "Unknown", "Unknown"
    if not ua_string:
        return browser, os_name, device
        
    ua_lower = ua_string.lower()
    
    if "mobile" in ua_lower or "android" in ua_lower or "iphone" in ua_lower:
        device = "Mobile"
    elif "tablet" in ua_lower or "ipad" in ua_lower:
        device = "Tablet"
    else:
        device = "Desktop"

    if "windows" in ua_lower:
        os_name = "Windows"
    elif "mac os" in ua_lower:
        os_name = "MacOS"
    elif "linux" in ua_lower:
        os_name = "Linux"
    elif "android" in ua_lower:
        os_name = "Android"
    elif "ios" in ua_lower or "iphone" in ua_lower:
        os_name = "iOS"

    if "chrome" in ua_lower and "edg" not in ua_lower:
        browser = "Chrome"
    elif "safari" in ua_lower and "chrome" not in ua_lower:
        browser = "Safari"
    elif "firefox" in ua_lower:
        browser = "Firefox"
    elif "edg" in ua_lower:
        browser = "Edge"
        
    return browser, os_name, device

async def process_event(db: AsyncSession, redis_client, event_id: str, event_data: dict):
    short_code = event_data.get("short_code")
    clicked_at_str = event_data.get("clicked_at")
    ip_hash = event_data.get("ip_hash")
    user_agent = event_data.get("user_agent", "")
    referrer = event_data.get("referrer", "")
    
    clicked_at = datetime.fromisoformat(clicked_at_str)
    
    browser, os_name, device = parse_user_agent(user_agent)
    
    click = ClickEvent(
        short_code=short_code,
        clicked_at=clicked_at,
        ip_hash=ip_hash,
        user_agent=user_agent,
        browser=browser,
        device=device,
        os=os_name,
        referrer=referrer
    )
    db.add(click)
    
    today_str = clicked_at.strftime("%Y-%m-%d")
    pipe = redis_client.pipeline()
    pipe.sadd("flush_pending:short_codes", short_code)
    pipe.incr(f"stats:{short_code}:total")
    pipe.incr(f"stats:{short_code}:date:{today_str}")
    if ip_hash:
        pipe.sadd(f"stats:{short_code}:unique:{today_str}", ip_hash)
    
    await db.commit()
    await pipe.execute()
    
    # ACK and clear retries
    await redis_client.xack(STREAM_KEY, GROUP_NAME, event_id)
    await redis_client.hdel("analytics_retries", event_id)
    logger.info(f"Processed event {event_id} for {short_code}")

async def handle_failed_event(redis_client, event_id: str, event_data: dict, error_msg: str):
    retry_count = await redis_client.hincrby("analytics_retries", event_id, 1)
    if retry_count > MAX_RETRIES:
        logger.warning(f"Event {event_id} exceeded max retries. Moving to DLQ.")
        event_data["error_reason"] = error_msg
        await redis_client.xadd(DLQ_STREAM_KEY, event_data)
        await redis_client.xack(STREAM_KEY, GROUP_NAME, event_id)
        await redis_client.hdel("analytics_retries", event_id)
    else:
        logger.warning(f"Event {event_id} failed (attempt {retry_count}). Will retry later.")

async def process_messages(redis_client, stream_id=">"):
    messages = await redis_client.xreadgroup(
        groupname=GROUP_NAME,
        consumername=CONSUMER_NAME,
        streams={STREAM_KEY: stream_id},
        count=10,
        block=2000 if stream_id == ">" else None
    )

    if not messages:
        return False
    
    processed_any = False
    for stream, events in messages:
        for event_id, event_data in events:
            processed_any = True
            async with async_session_maker() as db:
                try:
                    await process_event(db, redis_client, event_id, event_data)
                except Exception as e:
                    logger.error(f"Error processing event {event_id}: {e}")
                    await db.rollback()
                    await handle_failed_event(redis_client, event_id, event_data, str(e))
    return processed_any

async def run_worker():
    backoff = 1
    max_backoff = 60

    while True:
        try:
            await cache_service.connect()
            redis_client = cache_service._get_connection(STREAM_KEY)
            
            if not redis_client:
                logger.error("No Redis client available for stream")
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, max_backoff)
                continue

            # Ensure group exists
            try:
                await redis_client.xgroup_create(STREAM_KEY, GROUP_NAME, id="0", mkstream=True)
            except Exception as e:
                if "BUSYGROUP" not in str(e):
                    raise e

            logger.info(f"Analytics Worker {CONSUMER_NAME} started listening to {STREAM_KEY}")
            backoff = 1  # Reset backoff on successful connection

            # Process Pending Entries (PEL) first
            logger.info("Checking for pending entries (PEL)...")
            while True:
                has_pending = await process_messages(redis_client, stream_id="0")
                if not has_pending:
                    break
                await asyncio.sleep(0.5)

            # Process new entries
            logger.info("Listening for new entries...")
            while True:
                await process_messages(redis_client, stream_id=">")

        except redis.exceptions.RedisError as e:
            logger.error(f"Redis connection error: {e}. Reconnecting in {backoff}s...")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, max_backoff)
        except Exception as e:
            logger.error(f"Worker loop fatal error: {e}. Reconnecting in {backoff}s...")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, max_backoff)

if __name__ == "__main__":
    asyncio.run(run_worker())
