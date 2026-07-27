from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import logging
from app.websocket.manager import manager

logger = logging.getLogger(__name__)

router = APIRouter()

@router.websocket("/ws/analytics")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # We don't expect messages from the client, just keep connection open
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
