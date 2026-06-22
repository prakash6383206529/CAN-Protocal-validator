import asyncio
import json
import time
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .can_bus import CANBus
from .nodes.vcu_node import VCUNode
from .nodes.bms_node import BMSNode
# from .nodes.mcu_node import MCUNode   # same pattern
# from .nodes.chg_node import CHGNode
# from .nodes.hmi_node import HMINode

app = FastAPI(title="DAO CAN V3.4 Simulator")
bus = CANBus()
clients: list[WebSocket] = []

# Create nodes
vcu = VCUNode(bus)
bms = BMSNode(bus)
# mcu = MCUNode(bus)
# chg = CHGNode(bus)
# hmi = HMINode(bus)

nodes = {"VCU": vcu, "BMS": bms}

async def broadcast_to_frontend(frame: dict):
    """Push every CAN frame to all browser clients."""
    msg = json.dumps({
        "type": "frame",
        "can_id": hex(frame["can_id"]),
        "data": frame.get("data", []),
        "sender": frame.get("sender", "?"),
        "timestamp": frame.get("timestamp", time.time()),
    })
    dead = []
    for ws in clients:
        try:
            await ws.send_text(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        clients.remove(ws)

bus.subscribe_all(broadcast_to_frontend)

@app.on_event("startup")
async def startup():
    for n in nodes.values():
        await n.start()

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    clients.append(ws)
    try:
        while True:
            raw = await ws.receive_text()
            cmd = json.loads(raw)
            await handle_command(cmd)
    except WebSocketDisconnect:
        clients.remove(ws)

async def handle_command(cmd: dict):
    action = cmd.get("action")
    if action == "start_handshake":
        await vcu.start_handshake()
    elif action == "inject_fault":
        node = nodes.get(cmd.get("node"))
        if node:
            node.inject_fault(cmd.get("fault_type"), cmd.get("params", {}))
    elif action == "clear_faults":
        node = nodes.get(cmd.get("node"))
        if node:
            node.clear_faults()
    elif action == "get_status":
        status = {n: nodes[n].get_status() for n in nodes}
        # push to clients
        msg = json.dumps({"type": "status", "data": status})
        for ws in clients:
            try:
                await ws.send_text(msg)
            except Exception:
                pass
    elif action == "run_scenario":
        scenario = cmd.get("scenario")
        asyncio.create_task(run_scenario(scenario))

async def run_scenario(name: str):
    if name == "normal_boot":
        await vcu.broadcast_enable(True)
        await asyncio.sleep(0.2)
        await vcu.start_handshake()
    elif name == "bms_overtemp":
        bms.inject_fault("TEMP_OVERTEMP")
    elif name == "soc_drain":
        bms.inject_fault("SOC_DRAIN_FAST")

app.mount("/", StaticFiles(directory="frontend", html=True), name="static")