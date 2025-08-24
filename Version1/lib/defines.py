from dataclasses import dataclass
from __future__ import annotations
from typing import Optional, Tuple
import math
import camera_data_pb2 as cam_data

@dataclass(slots=True)
class RobotDataAll:
    # ---- UndercarriageCMD (TX) ----
    desired_colour: int = 0xFFFFFFFF
    move_dir: float = 0.0
    move_pwr: float = 0.0
    x_comp: float = 0.0
    y_comp: float = 0.0
    control: bool = True
    running: bool = True
    desired_threshold: float = -1.0

    # ---- UndercarriageInfo (RX) ----
    line_dir: Optional[float] = None
    line_dir: Optional[float] = None
    yaw: Optional[float] = None
    button_states: int = 0

    # ---- Constants ----
    
    # ---- Helpers ----
    def set_move_vector(self, vx: float, vy: float) -> None:
        self.x_comp = float(vx)
        self.y_comp = float(vy)
    
    def set_move_polar(self, move_pwr: float, move_dir: float)-> None:
        self.move_dir = move_dir
        self.move_pwr = move_pwr
    
    def brake(self) -> None:
        self.move_dir = -1.0
        self.move_pwr = 0.0
        self.x_comp = 0.0
        self.y_comp = 0.0

    def to_cmd_proto(self) -> cam_data.UndercarriageCMD:
        m = cam_data.UndercarriageCMD()
        m.desired_colour = int(self.desired_colour)
        m.move_dir = float(self.move_dir)
        m.move_pwr = float(self.move_pwr)
        m.x_comp = float(self.x_comp)
        m.y_comp = float(self.y_comp)
        m.control = bool(self.control)
        m.running = bool(self.running)
        m.desired_threshold = float(self.desired_threshold)
        return m

    def parse_rx_struct(self, msg: cam_data.UndercarriageInfo)-> None:
        try:
            self.line_dir = float(msg.line_dir) if msg.HasField("line_dir") else None
            self.line_dist = float(msg.line_dist) if msg.HasField("line_dist") else None
            self.yaw = float(msg.yaw) if msg.HasField("yaw") else None 
        except ValueError:
            self.line_dir 

        self.button_states = int(msg.button_states)  