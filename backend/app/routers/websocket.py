"""WebSocket progress streaming."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.runtime_state import stream_channel

router = APIRouter()


class ConnectionManager:
    """Track active websocket connections by session id."""

    def __init__(self) -> None:
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.setdefault(session_id, []).append(websocket)

    def disconnect(self, session_id: str, websocket: WebSocket) -> None:
        if session_id not in self.active_connections:
            return
        if websocket in self.active_connections[session_id]:
            self.active_connections[session_id].remove(websocket)
        if not self.active_connections[session_id]:
            self.active_connections.pop(session_id, None)


manager = ConnectionManager()


async def _forward_messages(websocket: WebSocket, session_id: str) -> None:
    async for message in stream_channel(f"progress:{session_id}"):
        await websocket.send_text(message)


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
    """Forward session progress events to connected clients."""
    await manager.connect(session_id, websocket)
    forward_task = asyncio.create_task(_forward_messages(websocket, session_id))
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(session_id, websocket)
    finally:
        forward_task.cancel()
