"""Edge case scenarios for testing."""

from typing import List
from ..nodes.base_node import BaseNode
from ..protocol.frame_builder import CANFrame


class HandshakeTimeoutScenario:
    """Scenario where handshake times out."""
    
    def __init__(self, nodes: List[BaseNode]):
        """
        Initialize handshake timeout scenario.
        
        Args:
            nodes: List of CAN nodes
        """
        self.nodes = {node.node_name: node for node in nodes}
        self.timeout_counter = 0
        self.timeout_limit = 50  # cycles
    
    def run_step(self) -> List[CANFrame]:
        """Execute handshake timeout."""
        frames = []
        
        if self.timeout_counter < self.timeout_limit:
            # VCU keeps sending handshake
            vcu = self.nodes.get("VCU")
            if vcu:
                frames.append(vcu.send_handshake())
            self.timeout_counter += 1
        else:
            # Timeout - set fault
            vcu = self.nodes.get("VCU")
            if vcu:
                vcu.state = "FAULT"
        
        return frames


class CRCFailureScenario:
    """Scenario where CRC check fails."""
    
    def __init__(self, nodes: List[BaseNode]):
        """
        Initialize CRC failure scenario.
        
        Args:
            nodes: List of CAN nodes
        """
        self.nodes = {node.node_name: node for node in nodes}
        self.error_count = 0
    
    def introduce_crc_error(self, frame: CANFrame) -> CANFrame:
        """
        Introduce a CRC error in the frame.
        
        Args:
            frame: Original frame
            
        Returns:
            Frame with corrupted CRC
        """
        # Corrupt the last two bytes (CRC)
        if len(frame.data) >= 8:
            corrupted_data = bytearray(frame.data)
            corrupted_data[6] ^= 0xFF  # Flip CRC byte 1
            corrupted_data[7] ^= 0xFF  # Flip CRC byte 2
            
            return CANFrame(frame.can_id, bytes(corrupted_data), frame.dlc)
        
        return frame


class MessageOrderingScenario:
    """Scenario with out-of-order messages."""
    
    def __init__(self, nodes: List[BaseNode]):
        """
        Initialize message ordering scenario.
        
        Args:
            nodes: List of CAN nodes
        """
        self.nodes = {node.node_name: node for node in nodes}
        self.message_queue = []
    
    def queue_messages(self, frames: List[CANFrame]):
        """Queue messages for random order delivery."""
        self.message_queue.extend(frames)
    
    def get_next_message(self):
        """Get next message from queue."""
        if self.message_queue:
            # Random shuffle for out-of-order delivery
            import random
            if len(self.message_queue) > 1:
                idx = random.randint(0, len(self.message_queue) - 1)
            else:
                idx = 0
            
            msg = self.message_queue[idx]
            self.message_queue.pop(idx)
            return msg
        
        return None
