import asyncio
from .base_node import BaseNode
from ..protocol.can_ids import CANID, CMD_HANDSHAKE
from ..protocol.frame_builder import single_frame
import random

class VCUNode(BaseNode):
    def __init__(self, bus):
        super().__init__("VCU", bus)
        self.handshake_done = True   # VCU is master, always active
        self._hb_seq = 0
        self.state = {"heartbeat_seq": 0, "broadcast_enabled": True}
        # Subscribe to all handshake responses
        self.bus.subscribe(CANID.HANDSHAKE_VCU_MCU_1, self._on_handshake_ack)
        self.bus.subscribe(CANID.HANDSHAKE_VCU_BMS_1, self._on_handshake_ack)
        self.bus.subscribe(CANID.HANDSHAKE_VCU_CHG,   self._on_handshake_ack)
        self.bus.subscribe(CANID.HANDSHAKE_VCU_HMI,   self._on_handshake_ack)

    async def _start_tasks(self):
        t1 = asyncio.create_task(self._heartbeat_loop())
        self._tasks = [t1]

    async def start_handshake(self):
        """VCU initiates handshake with all nodes."""
        targets = [
            (CANID.HANDSHAKE_VCU_MCU_1, "MCU_1"),
            (CANID.HANDSHAKE_VCU_BMS_1, "BMS_1"),
            (CANID.HANDSHAKE_VCU_CHG,   "CHG"),
            (CANID.HANDSHAKE_VCU_HMI,   "HMI"),
        ]
        for can_id, name in targets:
            key = random.randint(0, 0xFFFF)
            payload = bytes([0x00, 0x01, key >> 8, key & 0xFF])  # enc_type=1, random key
            f = single_frame(can_id, CMD_HANDSHAKE, payload)
            await self.bus.send(f, "VCU")
            await asyncio.sleep(0.1)

    async def _on_handshake_ack(self, frame: dict):
        # In real system, verify key. Here just mark done.
        pass

    async def broadcast_enable(self, enable: bool):
        val = 0x01 if enable else 0x02
        f = {"can_id": CANID.VCU_BROADCAST,
             "data": [0x20, 0x10, val, 0, 0, 0, 0, 0]}
        await self.bus.send(f, "VCU")
        self.state["broadcast_enabled"] = enable

    async def _heartbeat_loop(self):
        while self.enabled:
            seq = self._hb_seq
            self._hb_seq = (self._hb_seq + 1) % 65536
            self.state["heartbeat_seq"] = seq
            f = {"can_id": CANID.VCU_HEARTBEAT,
                 "data": [0x20, 0x00, seq >> 8, seq & 0xFF, 0, 0, 0, 0]}
            await self.bus.send(f, "VCU")
            await asyncio.sleep(0.5)