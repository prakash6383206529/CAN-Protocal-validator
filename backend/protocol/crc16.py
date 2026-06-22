def crc16_ccitt(data: bytes) -> int:
    """CRC-16/CCITT-FALSE used in DAO CAN frames."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc

def crc_bytes(data: bytes) -> tuple[int, int]:
    crc = crc16_ccitt(data)
    return (crc >> 8) & 0xFF, crc & 0xFF