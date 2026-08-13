"""
WebSocket connection manager — spec section 22 (Real-Time Architecture).

WHY connections are grouped by restaurant_id instead of one global broadcast
list: spec section 33's multi-tenant readiness means a future second
restaurant's kitchen tablet must never see the first restaurant's order
events. Scoping broadcasts by restaurant_id from the start (even though
Phase 2-7 only ever has one restaurant in practice) costs nothing now and
prevents a real data-isolation bug the day a second tenant is onboarded.

WHY an in-memory dict instead of Redis pub/sub for Phase 7: a single-process
`uvicorn --workers 1` (or the Docker default) deployment doesn't need
cross-process broadcast — every connected client is already reachable
in-process. REDIS_URL is wired into settings specifically so this can be
swapped for Redis pub/sub later without changing any caller of `manager.
broadcast()`, once horizontal scaling (multiple backend replicas behind
Nginx) makes in-memory broadcast insufficient.
"""

import json
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, restaurant_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[restaurant_id].add(websocket)

    def disconnect(self, restaurant_id: str, websocket: WebSocket) -> None:
        self._connections[restaurant_id].discard(websocket)
        if not self._connections[restaurant_id]:
            del self._connections[restaurant_id]

    async def broadcast(self, restaurant_id: str, event_type: str, payload: dict) -> None:
        """
        WHY failures on one socket don't raise/abort the whole broadcast: a
        kitchen tablet's WiFi dropping mid-shift shouldn't prevent the
        owner's laptop and the cashier's phone from getting the same order
        update — each send is isolated so one dead connection doesn't take
        the others down with it (spec section 22's "all connected devices
        should receive the update immediately" — the working ones still
        should, even if one has gone stale).
        """
        connections = list(self._connections.get(restaurant_id, set()))
        if not connections:
            return

        message = json.dumps({"type": event_type, "data": payload}, default=str)
        for connection in connections:
            try:
                await connection.send_text(message)
            except Exception:
                self.disconnect(restaurant_id, connection)


# WHY a module-level singleton instead of a FastAPI dependency-injected
# instance: all websocket connections and all broadcast-triggering HTTP
# routes (orders.py, platforms.py) need to share the exact same in-memory
# connection registry within one process — a singleton is the simplest way
# to guarantee that without threading a manager instance through every
# route's dependency signature.
manager = ConnectionManager()
