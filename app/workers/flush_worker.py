import asyncio
import logging
import json
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from app.db.database import async_session_maker
from app.services.cache import cache_service
from app.db.models import URLStatistics, DailyStatistics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def flush_stats(db: AsyncSession, redis_client):
    short_codes = await redis_client.smembers("flush_pending:short_codes")
    if not short_codes:
        return False
        
    updated_stats = []
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for short_code in short_codes:
        # Get counts
        total_clicks = await redis_client.get(f"stats:{short_code}:total") or 0
        today_clicks = await redis_client.get(f"stats:{short_code}:date:{today_str}") or 0
        unique_visitors = await redis_client.scard(f"stats:{short_code}:unique:{today_str}")
        
        total_clicks = int(total_clicks)
        today_clicks = int(today_clicks)

        if total_clicks == 0 and today_clicks == 0:
            # Nothing to update, just remove from pending
            await redis_client.srem("flush_pending:short_codes", short_code)
            continue

        # UPSERT url_statistics
        stmt_url = insert(URLStatistics).values(
            short_code=short_code,
            total_clicks=total_clicks,
            today_clicks=today_clicks,
            unique_visitors=unique_visitors,
            last_clicked_at=datetime.now(timezone.utc)
        )
        stmt_url = stmt_url.on_conflict_do_update(
            index_elements=['short_code'],
            set_={
                'total_clicks': URLStatistics.total_clicks + stmt_url.excluded.total_clicks,
                'today_clicks': URLStatistics.today_clicks + stmt_url.excluded.today_clicks,
                'unique_visitors': URLStatistics.unique_visitors + stmt_url.excluded.unique_visitors,
                'last_clicked_at': stmt_url.excluded.last_clicked_at,
                'updated_at': datetime.now(timezone.utc)
            }
        )
        await db.execute(stmt_url)

        # UPSERT daily_statistics
        stmt_daily = insert(DailyStatistics).values(
            short_code=short_code,
            date=datetime.now(timezone.utc).date(),
            clicks=today_clicks,
            unique_visitors=unique_visitors
        )
        stmt_daily = stmt_daily.on_conflict_do_update(
            constraint='uq_daily_stats_short_code_date',
            set_={
                'clicks': DailyStatistics.clicks + stmt_daily.excluded.clicks,
                'unique_visitors': DailyStatistics.unique_visitors + stmt_daily.excluded.unique_visitors
            }
        )
        await db.execute(stmt_daily)

        updated_stats.append({
            "short_code": short_code,
            "total_clicks": total_clicks,
            "today_clicks": today_clicks,
            "unique_visitors": unique_visitors
        })

        # Reset counters
        pipe = redis_client.pipeline()
        pipe.delete(f"stats:{short_code}:total")
        pipe.delete(f"stats:{short_code}:date:{today_str}")
        pipe.delete(f"stats:{short_code}:unique:{today_str}")
        pipe.srem("flush_pending:short_codes", short_code)
        await pipe.execute()

    await db.commit()

    # Broadcast via Redis PubSub
    if updated_stats:
        payload = json.dumps({"type": "analytics_update", "data": updated_stats})
        await redis_client.publish("analytics_updates", payload)
        logger.info(f"Flushed stats for {len(updated_stats)} short codes and broadcasted.")
        return True
    
    return False

async def run_worker():
    await cache_service.connect()
    # Any redis node is fine, we just use the first one
    redis_client = cache_service._get_connection("analytics_stream")
    
    if not redis_client:
        logger.error("No Redis client available for Flush Worker")
        return

    logger.info("Flush Worker started.")

    while True:
        try:
            async with async_session_maker() as db:
                await flush_stats(db, redis_client)
        except Exception as e:
            logger.error(f"Flush Worker error: {e}")
        
        await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(run_worker())
