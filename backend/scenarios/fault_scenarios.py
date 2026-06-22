"""Fault condition scenarios."""

from typing import List
from ..nodes.base_node import BaseNode
from ..protocol.frame_builder import CANFrame


class FaultScenario:
    """Base class for fault scenarios."""
    
    def __init__(self, nodes: List[BaseNode], fault_type: str):
        """
        Initialize fault scenario.
        
        Args:
            nodes: List of CAN nodes
            fault_type: Type of fault to simulate
        """
        self.nodes = {node.node_name: node for node in nodes}
        self.fault_type = fault_type
        self.current_step = 0
        self.is_active = False
    
    def start_fault(self) -> List[CANFrame]:
        """Start the fault condition."""
        frames = []
        self.is_active = True
        
        if self.fault_type == "bms_fault":
            bms = self.nodes.get("BMS")
            if bms:
                bms.send_fault(0x01)  # Low voltage fault
                frames.append(bms.send_fault(0x01))
        
        elif self.fault_type == "mcu_overtemp":
            mcu = self.nodes.get("MCU")
            if mcu:
                mcu.temperature = 85
                frames.append(mcu.send_fault(0x02))  # Overtemp
        
        elif self.fault_type == "charger_fault":
            chg = self.nodes.get("CHG")
            if chg:
                chg.fault_code = 0x04
                frames.append(chg.send_fault(0x04))
        
        return frames
    
    def clear_fault(self) -> List[CANFrame]:
        """Clear the fault condition."""
        frames = []
        self.is_active = False
        
        if self.fault_type == "bms_fault":
            bms = self.nodes.get("BMS")
            if bms:
                bms.fault_code = 0x00
                frames.append(bms.send_status())
        
        elif self.fault_type == "mcu_overtemp":
            mcu = self.nodes.get("MCU")
            if mcu:
                mcu.temperature = 40
                mcu.motor_state = "READY"
                frames.append(mcu.send_response())
        
        elif self.fault_type == "charger_fault":
            chg = self.nodes.get("CHG")
            if chg:
                chg.fault_code = 0x00
                frames.append(chg.send_status())
        
        return frames


class BMSFaultScenario(FaultScenario):
    """BMS fault scenario."""
    
    def __init__(self, nodes: List[BaseNode]):
        super().__init__(nodes, "bms_fault")


class MCUOvertempScenario(FaultScenario):
    """MCU overtemperature scenario."""
    
    def __init__(self, nodes: List[BaseNode]):
        super().__init__(nodes, "mcu_overtemp")


class ChargerFaultScenario(FaultScenario):
    """Charger fault scenario."""
    
    def __init__(self, nodes: List[BaseNode]):
        super().__init__(nodes, "charger_fault")
