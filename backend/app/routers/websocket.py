"""WebSocket 实时进度推送

WS /ws/{session_id} — 订阅会话进度事件

实现细节：Phase 1 (T1.5)
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


class ConnectionManager:
    """管理活跃 WebSocket 连接"""

    def __init__(self) -> None:
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        self.active_connections[session_id].append(websocket)

    def disconnect(self, session_id: str, websocket: WebSocket) -> None:
        if session_id in self.active_connections:
            self.active_connections[session_id].remove(websocket)
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]

    async def broadcast(self, session_id: str, message: str) -> None:
        for connection in self.active_connections.get(session_id, []):
            await connection.send_text(message)


manager = ConnectionManager()


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
    """WebSocket 端点 — 订阅指定会话的进度事件

    Phase 1 (T1.5): 接入 Redis pub/sub 实时转发
    """
    await manager.connect(session_id, websocket)
    try:
        while True:
            # 保持连接，等待服务端推送
            data = await websocket.receive_text()
            # Echo back for connection testing
            await websocket.send_text(f"received: {data}")
    except WebSocketDisconnect:
        manager.disconnect(session_id, websocket)
