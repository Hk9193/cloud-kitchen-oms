"""
/ws/orders — spec section 22 (Real-Time Architecture).

WHY the JWT is passed as a query param (?token=...) instead of an
Authorization header: browsers' native WebSocket API cannot set custom
headers on the handshake request — this is a platform limitation, not a
design choice. A query-string token is the standard workaround used by
virtually every WebSocket-authenticated API. It's less ideal than a header
(query strings can end up in server access logs), which is why the access
token's short 30-minute lifetime (see core/config.py) matters even more
here than on regular HTTP calls.
"""

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.database import SessionLocal
from app.core.security import decode_token
from app.models.user import User
from app.websocket.manager import manager

router = APIRouter()


@router.websocket("/ws/orders")
async def orders_websocket(websocket: WebSocket, token: str = Query(...)):
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        await websocket.close(code=4401)  # WHY 4401: custom close codes >=4000 are reserved for app-defined use; 4401 mirrors HTTP 401 for an easy-to-recognize "unauthorized" signal to the frontend's reconnect logic.
        return

    db = SessionLocal()
    try:
        import uuid as _uuid

        user = db.get(User, _uuid.UUID(payload["sub"]))
        if user is None or not user.is_active:
            await websocket.close(code=4401)
            return
        restaurant_id = str(user.restaurant_id)
    finally:
        db.close()

    await manager.connect(restaurant_id, websocket)
    try:
        while True:
            # WHY this loop only receives and discards, never processes
            # incoming messages: spec section 22's data flow is one-directional
            # (Backend -> WebSocket -> Dashboard/Kitchen Display) — clients
            # don't send commands over this socket, they use the regular
            # REST API for that (PATCH .../status, etc.). This loop exists
            # purely to detect disconnects (awaiting receive raises
            # WebSocketDisconnect when the client goes away).
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(restaurant_id, websocket)
