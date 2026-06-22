import asyncio
import time
from abc import ABC, abstractmethod

class BaseNode(ABC):
    def __init__(self, node_id: str, bus):
        self.node_id = node_id
        self.bus = bus
        self.handshake_done = False
        self.enabled = False
        self.faults: list[str] = []
        self._tasks: list[asyncio.Task] = []
        self.state = {}    # node-specific live data

    def subscribe(self, can_id: int, handler):
        self.bus.subscribe(can_id, handler)

    async def start(self):
        self.enabled = True
        await self._start_tasks()

    async def stop(self):
        self.enabled = False
        for t in self._tasks:
            t.cancel()
        self._tasks.clear()

    @abstractmethod
    async def _start_tasks(self):
        pass

    def inject_fault(self, fault_type: str, params: dict = {}):
        self.faults.append(fault_type)

    def clear_faults(self):
        self.faults.clear()

    def get_status(self) -> dict:
        return {
            "node_id": self.node_id,
            "handshake_done": self.handshake_done,
            "enabled": self.enabled,
            "faults": self.faults,
            "state": self.state,
        }