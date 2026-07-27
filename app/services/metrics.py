import logging
from app.services.cache import cache_service

logger = logging.getLogger(__name__)

async def get_system_metrics():
    metrics = {
        "redis": {},
        "analytics_stream": {},
    }
    
    redis_client = cache_service._get_connection("metrics")
    if not redis_client:
        return metrics

    try:
        # Stream metrics
        try:
            stream_info = await redis_client.xinfo_stream("analytics_stream")
            metrics["analytics_stream"] = {
                "length": stream_info.get("length", 0),
                "groups": stream_info.get("groups", 0),
            }
        except Exception:
            metrics["analytics_stream"]["length"] = 0
            metrics["analytics_stream"]["groups"] = 0
        
        # Group metrics
        try:
            groups_info = await redis_client.xinfo_groups("analytics_stream")
            for group in groups_info:
                if group["name"] == "analytics_group":
                    metrics["analytics_stream"]["pending"] = group["pending"]
                    metrics["analytics_stream"]["consumers"] = group["consumers"]
        except Exception:
            pass
            
        # DLQ metrics
        try:
            dlq_len = await redis_client.xlen("analytics_dead_letter")
            metrics["analytics_stream"]["dead_letter_length"] = dlq_len
        except Exception:
            metrics["analytics_stream"]["dead_letter_length"] = 0
            
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        
    return metrics
