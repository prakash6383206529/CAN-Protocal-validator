"""MCU (Motor Control Unit) node implementation."""

from .base_node import BaseNode
from ..protocol.can_ids import MCU_STATUS, MCU_RESPONSE, MCU_FAULT, VCU_COMMAND
from ..protocol.frame_builder import FrameBuilder


class MCUNode(BaseNode):
    """Motor control unit node."""
    
    def __init__(self):
        super().__init__(node_id=0x02, node_name="MCU")
        self.motor_speed = 0
        self.motor_current = 0
        self.motor_state = "IDLE"
        self.temperature = 25
    
    def startup(self):
        """Initialize MCU on startup."""
        self.state = "STARTUP"
        self.is_active = True
        self.motor_state = "READY"
        print(f"[{self.node_name}] Starting up...")
    
    def send_status(self):
        """Send MCU status frame."""
        frame = FrameBuilder.create_frame(
            MCU_STATUS,
            state=self._get_state_code(),
            speed=self.motor_speed,
            current=self.motor_current
        )
        return frame
    
    def send_response(self, response_code: int = 0):
        """Send response to VCU command."""
        frame = FrameBuilder.create_frame(MCU_RESPONSE)
        return frame
    
    def send_fault(self, fault_code: int):
        """Send fault message."""
        frame = FrameBuilder.create_frame(MCU_FAULT)
        return frame
    
    def handle_vcu_command(self, frame):
        """Handle command from VCU."""
        cmd_type = frame.data[0] if len(frame.data) > 0 else 0
        
        if cmd_type == 0x01:  # Start motor
            self.motor_state = "RUNNING"
        elif cmd_type == 0x02:  # Stop motor
            self.motor_state = "IDLE"
        elif cmd_type == 0x03:  # Fault reset
            self.motor_state = "READY"
    
    def process(self):
        """Process MCU logic each cycle."""
        if self.is_active:
            self.state = "RUNNING"
            
            # Simulate temperature increase during operation
            if self.motor_state == "RUNNING":
                self.temperature = min(self.temperature + 0.1, 80)
                self.motor_current = min(self.motor_current + 0.5, 100)
            else:
                self.temperature = max(self.temperature - 0.05, 25)
                self.motor_current = max(self.motor_current - 0.5, 0)
            
            # Check temperature limits
            if self.temperature > 75:
                self.motor_state = "THERMAL_LIMIT"
    
    def shutdown(self):
        """Clean up MCU on shutdown."""
        self.state = "SHUTDOWN"
        self.is_active = False
        print(f"[{self.node_name}] Shutting down...")
    
    def _get_state_code(self) -> int:
        """Convert motor state to state code."""
        state_map = {
            "IDLE": 0x00,
            "READY": 0x01,
            "RUNNING": 0x02,
            "THERMAL_LIMIT": 0x03,
            "FAULT": 0xFF,
        }
        return state_map.get(self.motor_state, 0x00)
