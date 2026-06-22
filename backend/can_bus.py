import asyncio
import time
from typing import Callable

class CANBus:
    """
    In-memory simulated CAN bus.
    All nodes subscribe to IDs they care about.
    VCU broadcast goes to all.
    """
    def __init__(self):
        self._subscribers: dict[int, list[Callable]] = {}
        self._wildcard: list[Callable] = []   # receives every frame (logger, monitor)
        self.frame_log: list[dict] = []
        self.stats = {"total_frames": 0, "errors": 0}

    def subscribe(self, can_id: int, callback: Callable):
        self._subscribers.setdefault(can_id, []).append(callback)

    def subscribe_all(self, callback: Callable):
        """For logger / frontend monitor."""
        self._wildcard.append(callback)

    async def send(self, frame: dict, sender: str = "unknown"):
        """Deliver a frame to all subscribers + wildcards."""
        frame["timestamp"] = time.time()
        frame["sender"] = sender
        self.frame_log.append(frame)
        self.stats["total_frames"] += 1

        # Notify wildcards (logger, frontend)
        for cb in self._wildcard:
            await cb(frame)

        # Notify specific subscribers
        cid = frame["can_id"]
        for cb in self._subscribers.get(cid, []):
            await cb(frame)

    async def send_frames(self, frames: list[dict], sender: str, delay_ms: float = 2.0):
        """Send a sequence of frames with inter-frame gap."""
        for f in frames:
            await self.send(f, sender)
            await asyncio.sleep(delay_ms / 1000)