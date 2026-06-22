import struct
from .crc16 import crc_bytes

def pack_u16_be(value: float, scale: float = 1.0) -> bytes:
    """Pack float → 2-byte big-endian (MSB first). V3.4 standard."""
    raw = int(round(value / scale))
    raw = max(0, min(65535, raw))
    return struct.pack(">H", raw)

def unpack_u16_be(data: bytes, offset: int, scale: float = 1.0) -> float:
    raw = struct.unpack_from(">H", data, offset)[0]
    return raw * scale

def pack_temp(celsius: float) -> bytes:
    """V3.4 temperature: raw = (celsius + 40) / 0.1, 2 bytes BE."""
    raw = int((celsius + 40) / 0.1)
    raw = max(0, min(2400, raw))
    return struct.pack(">H", raw)

def unpack_temp(data: bytes, offset: int) -> float:
    raw = struct.unpack_from(">H", data, offset)[0]
    return raw * 0.1 - 40.0

def pack_soc(percent: float) -> bytes:
    """V3.4 SOC/SOH: raw = percent / 0.1, range 0-1000."""
    raw = int(percent / 0.1)
    raw = max(0, min(1000, raw))
    return struct.pack(">H", raw)

def unpack_soc(data: bytes, offset: int) -> float:
    raw = struct.unpack_from(">H", data, offset)[0]
    return raw * 0.1

def build_multi_frame(can_id: int, cmd: int, payload: bytes) -> list[dict]:
    """
    Build multi-frame CAN message per DAO protocol.
    Each frame = 8 bytes: [status, cmd, seq, data(6 bytes)]
    Last frame = CRC: [0x20, cmd, seq, CRCH, CRCL, 0,0,0]
    """
    frames = []
    chunks = [payload[i:i+6] for i in range(0, len(payload), 6)]
    crc_h, crc_l = crc_bytes(payload)

    for i, chunk in enumerate(chunks):
        is_last = (i == len(chunks) - 1)
        status = 0x20 if is_last else 0x10
        padded = chunk.ljust(6, b'\x00')
        frame_data = bytes([status, cmd, i]) + padded
        frames.append({
            "can_id": can_id,
            "data": list(frame_data),
            "seq": i
        })

    # CRC frame
    frames.append({
        "can_id": can_id,
        "data": [0x20, cmd, len(chunks), crc_h, crc_l, 0, 0, 0],
        "seq": len(chunks),
        "is_crc": True
    })
    return frames

def single_frame(can_id: int, cmd: int, payload: bytes) -> dict:
    """Single-frame message (status=0x20)."""
    padded = payload[:7].ljust(7, b'\x00')
    return {
        "can_id": can_id,
        "data": [0x20, cmd] + list(padded),
        "seq": 0
    }