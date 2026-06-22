import asyncio
import struct
import time
from .base_node import BaseNode
from ..protocol.can_ids import CANID, STATUS_NO_MORE, STATUS_HAS_MORE, CMD_HANDSHAKE, CMD_READ
from ..protocol.frame_builder import (
    pack_u16_be, pack_temp, pack_soc, build_multi_frame, single_frame
)

class BMSNode(BaseNode):
    def __init__(self, bus):
        super().__init__("BMS", bus)
        # V3.4 live state — all with proper resolutions
        self.state = {
            "rated_voltage":       60.0,    # V, 0.1V res
            "rated_capacity":      20000,   # 10mAh res
            "full_charge_cap":     20000,
            "remaining_cap":       16000,
            "charge_cycles":       42,
            "soc":                 78.5,    # %, 0.1% res
            "soh":                 96.2,
            "max_charge_voltage":  67.2,    # V, 0.1V res
            "max_discharge_cur":   60.0,    # A, 0.1A res
            "max_charge_cur":      20.0,
            "discharge_cur":       5.0,
            "charge_cur":          0.0,
            "bat_temp":            28.5,    # °C, 0.1°C res
            "low_temp_threshold":  0.0,
            "high_temp_threshold": 45.0,
            "fault_flags":         0x0000,
            "run_status":          0x0001,  # bit0=charging, bit1=discharging
            "cell_count":          16,
            "cell_type":           0x01,    # LFP
        }
        self._heartbeat_seq = 0
        self._setup_subscriptions()

    def _setup_subscriptions(self):
        self.subscribe(CANID.VCU_BROADCAST,       self._on_vcu_broadcast)
        self.subscribe(CANID.HANDSHAKE_VCU_BMS_1, self._on_handshake)
        self.subscribe(CANID.HANDSHAKE_VCU_BMS_2, self._on_handshake)
        self.subscribe(CANID.BMS_BASE_INFO_READ_1, self._on_base_info_read)
        self.subscribe(CANID.BMS_BASE_INFO_WRITE_1,self._on_base_info_write)

    async def _start_tasks(self):
        t1 = asyncio.create_task(self._heartbeat_loop())
        t2 = asyncio.create_task(self._status_loop())
        t3 = asyncio.create_task(self._simulate_physics())
        self._tasks = [t1, t2, t3]

    # --- Handlers ---
    async def _on_vcu_broadcast(self, frame: dict):
        data = frame["data"]
        if data[1] == 0x10:  # broadcast cmd
            self.enabled = (data[2] == 0x01)

    async def _on_handshake(self, frame: dict):
        data = frame["data"]
        if data[1] != CMD_HANDSHAKE:
            return
        random_key = (data[3] << 8) | data[4]
        verify_key = random_key ^ 0xA5A5   # simple XOR for simulation
        response = bytes([STATUS_NO_MORE, CMD_HANDSHAKE, verify_key >> 8, verify_key & 0xFF])
        f = single_frame(CANID.HANDSHAKE_VCU_BMS_1, CMD_HANDSHAKE, response[2:])
        await self.bus.send(f, self.node_id)
        self.handshake_done = True

    async def _on_base_info_read(self, frame: dict):
        if not self.handshake_done:
            return
        payload = self._build_base_info_payload()
        frames = build_multi_frame(CANID.BMS_BASE_INFO_READ_1, CMD_READ, payload)
        await self.bus.send_frames(frames, self.node_id)

    async def _on_base_info_write(self, frame: dict):
        # Parse incoming write and update state
        # simplified — real impl would parse full payload
        self.handshake_done = True

    # --- Frame builders ---
    def _build_base_info_payload(self) -> bytes:
        s = self.state
        payload = b""
        payload += bytes([0x01])                              # protocol version
        payload += bytes([0x01])                              # sw version
        payload += bytes([0x01])                              # hw version
        payload += bytes([0x1A, 0x01, 0x00])                 # fw: year=26, wk=1, serial=0
        payload += bytes([0, 0, 0, 0, 0, 0, 0, 0])          # SN high 8 bytes
        payload += bytes([0x1A, 0x01, 0, 0, 0, 0, 0, 0])   # SN low 8 bytes
        payload += bytes([0x00])                              # reserve
        payload += bytes([s["cell_type"]])                    # cell type
        payload += bytes([0x01])                              # cell supplier
        payload += bytes([s["cell_count"]])                   # cell strings
        payload += pack_u16_be(s["rated_voltage"], 0.1)      # rated voltage 0.1V
        payload += pack_u16_be(s["rated_capacity"] / 10)     # rated cap 10mAh
        payload += pack_u16_be(s["full_charge_cap"] / 10)
        payload += pack_u16_be(s["remaining_cap"] / 10)
        payload += struct.pack(">H", s["charge_cycles"])
        payload += pack_soc(s["soc"])                        # SOC 0.1%
        payload += pack_soc(s["soh"])                        # SOH 0.1%
        payload += pack_u16_be(s["max_charge_voltage"], 0.1)
        payload += pack_u16_be(s["max_discharge_cur"], 0.1)
        payload += pack_u16_be(s["max_charge_cur"], 0.1)
        payload += pack_temp(s["low_temp_threshold"])
        payload += pack_temp(s["high_temp_threshold"])
        return payload

    # --- Periodic loops ---
    async def _heartbeat_loop(self):
        """BMS heartbeat: 500ms"""
        while self.enabled:
            if self.handshake_done:
                seq = self._heartbeat_seq
                self._heartbeat_seq = (self._heartbeat_seq + 1) % 256
                f = {"can_id": CANID.BMS_HEARTBEAT_1, "data": [0x20, 0x00, seq, 0, 0, 0, 0, 0]}
                await self.bus.send(f, self.node_id)
            await asyncio.sleep(0.5)

    async def _status_loop(self):
        """BMS status & fault: 100ms"""
        while self.enabled:
            if self.handshake_done:
                await self._send_status()
                await self._send_run_info()
            await asyncio.sleep(0.1)

    async def _send_status(self):
        s = self.state
        fault = s["fault_flags"]
        data = [0x20, 0x00,
                (s["run_status"] >> 8) & 0xFF,
                s["run_status"] & 0xFF,
                (fault >> 8) & 0xFF,
                fault & 0xFF, 0, 0]
        f = {"can_id": CANID.BMS_STATUS_FAULT_1, "data": data}
        await self.bus.send(f, self.node_id)

    async def _send_run_info(self):
        s = self.state
        # Pack: discharge_cur(0.1A), charge_cur(0.1A), bat_temp(0.1°C), SOC(0.1%), SOH(0.1%), total_voltage(0.1V), fault_flags
        payload = (pack_u16_be(s["discharge_cur"], 0.1) +
                   pack_u16_be(s["charge_cur"], 0.1) +
                   pack_temp(s["bat_temp"]) +
                   pack_soc(s["soc"]) +
                   pack_soc(s["soh"]) +
                   pack_u16_be(s["rated_voltage"], 0.1))
        frames = build_multi_frame(CANID.BMS_RUN_INFO1_1, CMD_READ, payload)
        await self.bus.send_frames(frames, self.node_id, delay_ms=1.0)

    async def _simulate_physics(self):
        """Simple physics: drain SOC while discharging, charge while charging."""
        while self.enabled:
            s = self.state
            dt = 0.5  # 500ms tick

            if "SOC_DRAIN_FAST" in self.faults:
                s["soc"] = max(0.0, s["soc"] - 0.5)
            elif "TEMP_OVERTEMP" in self.faults:
                s["bat_temp"] = min(80.0, s["bat_temp"] + 0.5)
                s["fault_flags"] |= 0x0004
            elif s["charge_cur"] > 0:
                s["soc"] = min(100.0, s["soc"] + 0.05)
            else:
                s["soc"] = max(0.0, s["soc"] - 0.01)

            # Auto-fault on limits
            if s["soc"] < 10.0:
                s["fault_flags"] |= 0x0001   # low SOC fault
            if s["bat_temp"] > 50.0:
                s["fault_flags"] |= 0x0004   # overtemp fault

            await asyncio.sleep(dt)