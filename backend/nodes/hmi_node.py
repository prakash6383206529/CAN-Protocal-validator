"""HMI (Human Machine Interface) node implementation."""

from .base_node import BaseNode
from ..protocol.can_ids import HMI_DISPLAY, HMI_INPUT
from ..protocol.frame_builder import FrameBuilder


class HMINode(BaseNode):
    """HMI display and input node."""
    
    def __init__(self):
        super().__init__(node_id=0x05, node_name="HMI")
        self.display_mode = "STANDBY"
        self.user_input = None
        self.display_data = {}
    
    def startup(self):
        """Initialize HMI on startup."""
        self.state = "STARTUP"
        self.is_active = True
        self.display_mode = "WELCOME"
        print(f"[{self.node_name}] Starting up...")
    
    def send_display_update(self, data: dict):
        """
        Send display update frame.
        
        Args:
            data: Display data to send
        """
        self.display_data = data
        frame = FrameBuilder.create_frame(HMI_DISPLAY)
        return frame
    
    def handle_user_input(self, frame):
        """Handle user input from HMI."""
        if len(frame.data) > 0:
            self.user_input = frame.data[0]
    
    def process(self):
        """Process HMI logic each cycle."""
        if self.is_active:
            self.state = "RUNNING"
            
            # Update display based on user input
            if self.user_input == 0x01:  # Start button
                self.display_mode = "RUNNING"
            elif self.user_input == 0x02:  # Stop button
                self.display_mode = "STANDBY"
    
    def shutdown(self):
        """Clean up HMI on shutdown."""
        self.state = "SHUTDOWN"
        self.is_active = False
        self.display_mode = "OFF"
        print(f"[{self.node_name}] Shutting down...")
    
    def get_display_content(self) -> dict:
        """Get current display content."""
        return {
            "mode": self.display_mode,
            "data": self.display_data
        }
