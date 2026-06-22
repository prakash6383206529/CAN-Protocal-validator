"""CHG (Charger) node implementation."""

from .base_node import BaseNode
from ..protocol.can_ids import CHG_STATUS, CHG_COMMAND, CHG_FAULT
from ..protocol.frame_builder import FrameBuilder


class CHGNode(BaseNode):
    """Charger node."""
    
    def __init__(self):
        super().__init__(node_id=0x04, node_name="CHG")
        self.charger_state = "IDLE"
        self.output_voltage = 0  # V
        self.output_current = 0  # A
        self.charge_mode = "DC"
        self.fault_code = 0x00
    
    def startup(self):
        """Initialize charger on startup."""
        self.state = "STARTUP"
        self.is_active = True
        print(f"[{self.node_name}] Starting up...")
    
    def send_status(self):
        """Send charger status frame."""
        frame = FrameBuilder.create_frame(
            CHG_STATUS,
            state=self._get_state_code(),
            voltage=int(self.output_voltage),
            current=int(self.output_current)
        )
        return frame
    
    def handle_charge_command(self, frame):
        """Handle charging command."""
        cmd_type = frame.data[0] if len(frame.data) > 0 else 0
        
        if cmd_type == 0x01:  # Start charging
            self.charger_state = "CHARGING"
            self.output_voltage = 400
            self.output_current = 50
        elif cmd_type == 0x02:  # Stop charging
            self.charger_state = "IDLE"
            self.output_voltage = 0
            self.output_current = 0
    
    def send_fault(self, fault_code: int):
        """Send fault message."""
        self.fault_code = fault_code
        frame = FrameBuilder.create_frame(CHG_FAULT)
        return frame
    
    def process(self):
        """Process charger logic each cycle."""
        if self.is_active:
            if self.charger_state == "CHARGING":
                self.state = "RUNNING"
                # Simulate charging current reduction as battery fills
                self.output_current = max(10, self.output_current - 0.1)
            else:
                self.state = "IDLE"
    
    def shutdown(self):
        """Clean up charger on shutdown."""
        self.state = "SHUTDOWN"
        self.is_active = False
        self.charger_state = "IDLE"
        self.output_voltage = 0
        self.output_current = 0
        print(f"[{self.node_name}] Shutting down...")
    
    def _get_state_code(self) -> int:
        """Convert state to state code."""
        state_map = {
            "IDLE": 0x00,
            "STANDBY": 0x01,
            "CHARGING": 0x02,
            "CHARGING_COMPLETE": 0x03,
            "FAULT": 0xFF,
        }
        return state_map.get(self.charger_state, 0x00)
