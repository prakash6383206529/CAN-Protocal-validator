"""Normal power-on and handshake scenario."""

from typing import List
from ..nodes.base_node import BaseNode
from ..protocol.frame_builder import CANFrame


class NormalBootScenario:
    """Scenario for normal vehicle power-on."""
    
    def __init__(self, nodes: List[BaseNode]):
        """
        Initialize normal boot scenario.
        
        Args:
            nodes: List of CAN nodes
        """
        self.nodes = {node.node_name: node for node in nodes}
        self.current_step = 0
        self.total_steps = 5
    
    def run_step(self) -> List[CANFrame]:
        """
        Execute next step in the scenario.
        
        Returns:
            List of CAN frames to send
        """
        frames = []
        
        if self.current_step == 0:
            # VCU sends handshake
            vcu = self.nodes.get("VCU")
            if vcu:
                frames.append(vcu.send_handshake())
        
        elif self.current_step == 1:
            # MCU responds to handshake
            mcu = self.nodes.get("MCU")
            if mcu:
                frames.append(mcu.send_response(0x01))
        
        elif self.current_step == 2:
            # BMS responds to handshake
            bms = self.nodes.get("BMS")
            if bms:
                frames.append(bms.send_status())
        
        elif self.current_step == 3:
            # Charger responds to handshake
            chg = self.nodes.get("CHG")
            if chg:
                frames.append(chg.send_status())
        
        elif self.current_step == 4:
            # VCU confirms all connections ready
            vcu = self.nodes.get("VCU")
            if vcu:
                vcu.handshake_complete = True
                frames.append(vcu.send_status())
        
        self.current_step = min(self.current_step + 1, self.total_steps - 1)
        return frames
    
    def is_complete(self) -> bool:
        """Check if scenario is complete."""
        return self.current_step >= self.total_steps - 1
    
    def reset(self):
        """Reset scenario to start."""
        self.current_step = 0
