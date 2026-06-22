"""Full charge cycle scenario."""

from typing import List
from ..nodes.base_node import BaseNode
from ..protocol.frame_builder import CANFrame


class ChargingScenario:
    """Scenario for charging vehicle battery."""
    
    def __init__(self, nodes: List[BaseNode]):
        """
        Initialize charging scenario.
        
        Args:
            nodes: List of CAN nodes
        """
        self.nodes = {node.node_name: node for node in nodes}
        self.current_step = 0
        self.charge_progress = 0  # 0-100%
    
    def run_step(self) -> List[CANFrame]:
        """
        Execute next step in charging scenario.
        
        Returns:
            List of CAN frames to send
        """
        frames = []
        
        if self.current_step == 0:
            # User initiates charging
            chg = self.nodes.get("CHG")
            if chg:
                chg.charger_state = "CHARGING"
                chg.output_voltage = 400
                chg.output_current = 50
                frames.append(chg.send_status())
        
        elif self.current_step < 100:
            # Charging in progress
            bms = self.nodes.get("BMS")
            chg = self.nodes.get("CHG")
            
            if bms:
                bms.state_of_charge = min(100, bms.state_of_charge + 1)
                frames.append(bms.send_status())
            
            if chg:
                chg.output_current = max(10, 50 - (self.charge_progress * 0.4))
                frames.append(chg.send_status())
            
            self.charge_progress += 1
        
        else:
            # Charging complete
            chg = self.nodes.get("CHG")
            bms = self.nodes.get("BMS")
            
            if chg:
                chg.charger_state = "CHARGING_COMPLETE"
                chg.output_current = 0
                frames.append(chg.send_status())
            
            if bms:
                bms.state_of_charge = 100
                frames.append(bms.send_status())
        
        self.current_step += 1
        return frames
    
    def is_complete(self) -> bool:
        """Check if charging is complete."""
        return self.current_step > 100
    
    def reset(self):
        """Reset scenario to start."""
        self.current_step = 0
        self.charge_progress = 0
