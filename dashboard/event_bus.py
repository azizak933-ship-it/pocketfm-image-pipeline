"""
EventBus — asyncio-based fan-out event system.

Any producer calls bus.emit(event) and the event is pushed
to every connected WebSocket client's queue.
"""

import asyncio
from datetime import datetime, timezone


class EventBus:
    def __init__(self):
        self._subscribers: set[asyncio.Queue] = set()
        self._loop = None  # type: Optional[asyncio.AbstractEventLoop]

    def subscribe(self) -> asyncio.Queue:
        q = asyncio.Queue(maxsize=500)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        self._subscribers.discard(q)

    def emit(self, event: dict):
        """Push an event to all subscriber queues. Safe to call from sync code."""
        if "ts" not in event:
            event["ts"] = datetime.now(timezone.utc).isoformat()

        for q in list(self._subscribers):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                # Drop oldest event for slow clients
                try:
                    q.get_nowait()
                    q.put_nowait(event)
                except (asyncio.QueueEmpty, asyncio.QueueFull):
                    pass


# Module-level singleton
bus = EventBus()
