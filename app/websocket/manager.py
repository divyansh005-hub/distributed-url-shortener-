import asyncio
import logging
from typing import List
from fastapi import WebSocket

from app.services.cache import cache_service

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: str):
        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error sending message to websocket: {e}")
                self.disconnect(connection)

manager = ConnectionManager()

async def listen_for_redis_updates():
    """Background task to listen to Redis PubSub for analytics updates."""
    # Note: wait a brief moment for cache_service to be fully connected
    await asyncio.sleep(1)
    
    redis_client = cache_service._get_connection("analytics_stream")
    if not redis_client:
        logger.error("No Redis client available for PubSub")
        return
        
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("analytics_updates")
    
    logger.info("Subscribed to Redis PubSub channel: analytics_updates")
    
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode("utf-8")
                await manager.broadcast(data)
    except asyncio.CancelledError:
        logger.info("Redis PubSub listener cancelled.")
    except Exception as e:
        logger.error(f"Redis PubSub listener error: {e}")
