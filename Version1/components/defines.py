# lib/defines.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Tuple
import math
from . import camera_data_pb2 as cam_data  # proto in the same package
from . import buttons

@dataclass(slots=True)
class RobotDataAll:
    # ---- UndercarriageCMD (TX) ----
    desired_colour: int = 0xFFFFFFFF
    move_dir: float = 0.0         # deg [0..360); 0xFFFFFFFF means "brake" per your spec
    move_pwr: float = 0.0
    x_comp: float = 0.0           # robot-centric X
    y_comp: float = 0.0           # robot-centric Y
    control: bool = True
    running: bool = True
    desired_threshold: float = -1.0

    # ---- UndercarriageInfo (RX) ----
    line_dir: Optional[float] = None
    line_dist: Optional[float] = None
    yaw: Optional[float] = None
    buttons: buttons.Buttons = None

    # ---------- helpers ----------
    @staticmethod
    def _norm360(a: float) -> float:
        a %= 360.0
        return a if a >= 0.0 else a + 360.0

    @staticmethod
    def _vec_to_polar(vx: float, vy: float) -> Tuple[float, float]:
        pwr = math.hypot(vx, vy)
        ang = math.degrees(math.atan2(vy, vx))
        if ang < 0: ang += 360.0
        return ang, pwr

    @staticmethod
    def _polar_to_vec(dir_deg: float, pwr: float) -> Tuple[float, float]:
        r = math.radians(dir_deg)
        return pwr * math.cos(r), pwr * math.sin(r)

    # --- keep polar & vector in sync for TX ---
    def set_cmd_vector(self, vx: float, vy: float) -> None:
        self.x_comp = float(vx)
        self.y_comp = float(vy)
        self.move_dir, self.move_pwr = self._vec_to_polar(self.x_comp, self.y_comp)

    def set_cmd_polar(self, move_dir: float, move_pwr: float) -> None:
        self.move_dir = self._norm360(float(move_dir))
        self.move_pwr = float(move_pwr)
        self.x_comp, self.y_comp = self._polar_to_vec(self.move_dir, self.move_pwr)

    def brake(self) -> None:
        self.move_dir = float(0xFFFFFFFF)
        self.move_pwr = 0.0
        self.x_comp = 0.0
        self.y_comp = 0.0

    # --- protobuf glue ---
    def to_cmd_proto(self) -> cam_data.UndercarriageCMD:
        m = cam_data.UndercarriageCMD()
        m.desired_colour    = int(self.desired_colour)
        m.move_dir          = float(self.move_dir)
        m.move_pwr          = float(self.move_pwr)
        m.x_comp            = float(self.x_comp)
        m.y_comp            = float(self.y_comp)
        m.control           = bool(self.control)
        m.running           = bool(self.running)
        m.desired_threshold = float(self.desired_threshold)
        return m

    def parse_rx_proto(self, msg: cam_data.UndercarriageInfo) -> None:
        """Copy RX info fields. If your proto uses 'optional', HasField() works; else just copy."""
        try:
            self.line_dir  = float(msg.line_dir)  if msg.HasField("line_dir")  else None
            self.line_dist = float(msg.line_dist) if msg.HasField("line_dist") else None
            self.yaw       = float(msg.yaw)       if msg.HasField("yaw")       else None
        except ValueError:
            # Non-optional scalars in proto3 (no presence): copy as-is
            self.line_dir  = float(msg.line_dir)
            self.line_dist = float(msg.line_dist)
            self.yaw       = float(msg.yaw)
        self.button_states = int(msg.button_states)
