from __future__ import annotations
from dataclasses import dataclass, field, asdict, replace
from typing import Any, Dict, Optional, Type
import proto.camera_data_pb2 as cam_data
from . import buttons
"""
Input data format:
{
    "has_ball": bool
    "ball_exists": bool
    "ball_dir": float
    "ball_dist": floats
    "line_dir": floats
    "line_dist": float
    "goal_yellow" : {"dir": float, "found": bool}
    "goal_blue" : {"dir": float, "found": bool}
    "pos" : {"x": float, "y": float}
}
"""
@dataclass
class GoalData:
  dir: float = float(0)
  dist: float = float(0)
  found: bool = False

@dataclass
class LinePoint:
  dir: float = 0.0
  dist: float = 0.0

@dataclass
class RobotPos:
  x: float = 0.0
  y: float = 0.0
  dist_euclidian: float = 0.0

@dataclass
class DataStruct:
  # ---- robot info ----
  buttons: buttons.Buttons = field(default_factory=buttons.Buttons)
  yaw: float = -1.0
  has_ball: bool = False
  ball_exists: bool = False
  ball_dir: float = float(-1.0)
  ball_dist: float = float(0.0)
  line_dir: Optional[float] = None
  line_dist: Optional[float] = None
  vision_line_points: list = field(default_factory=list)  # list[LinePoint], from camera white-line detection
  goal_yellow: GoalData = field(default_factory=GoalData)
  goal_blue: GoalData = field(default_factory=GoalData)
  pos: RobotPos = field(default_factory=RobotPos)
  ball_front: bool = False
  ball_back: bool = False
  target_yellow: bool = False
  target_blue: bool = False
  # ---- command output ----
  output: cam_data.UndercarriageCMD = None

  
  # ---- helpers ----
  @classmethod
  def from_dict(cls, d: Dict[str, Any]) -> "DataStruct":
    gy = d.get("goal_yellow", {}) or {}
    gb = d.get("goal_blue", {}) or {}
    return cls(
        has_ball=bool(d.get("has_ball", False)),
        ball_exists=bool(d.get("ball_exists", False)),
        ball_dir=d.get("ball_dir"),
        ball_dist=float(d.get("ball_dist", float("inf"))),
        line_dir=d.get("line_dir"),
        line_dist=d.get("line_dist"),
        goal_yellow=GoalData(dir=gy.get("dir"), found=bool(gy.get("found", False))),
        goal_blue=GoalData(dir=gb.get("dir"),  found=bool(gb.get("found", False))),
        pos=RobotPos(**d.get("pos", {})) if d.get("pos") else RobotPos(),
    )
  
  def __str__(self) -> str:
    def f(x):
        return "None" if x is None else (f"{x:.2f}" if isinstance(x, float) else str(x))
    btns = self.buttons.hex(" ") if isinstance(self.buttons, (bytes, bytearray)) else str(self.buttons)
    gy_dir  = getattr(self.goal_yellow, "dir", None); gy_found = getattr(self.goal_yellow, "found", None)
    gb_dir  = getattr(self.goal_blue,   "dir", None); gb_found = getattr(self.goal_blue,   "found", None)
    out_t = type(self.output).__name__ if self.output is not None else "None"
    return (
        "Data("
        f"yaw={f(self.yaw)}, has_ball={self.has_ball}, ball={self.ball_exists}, "
        f"b_dir={f(self.ball_dir)}, b_dist={f(self.ball_dist)}, "
        f"l_dir={f(self.line_dir)}, l_dist={f(self.line_dist)}, "
        f"Y=({f(gy_dir)},{gy_found}), B=({f(gb_dir)},{gb_found}), "
        f"pos={self.pos}, btns={btns}, out={out_t}"
        ")"
    )

@dataclass(frozen=True)
class Transition:
  target: Optional[Type["State"]]
  data: Dict[str, Any] | None = None


class State:
  """
  Vars:

  ctx -> context, provides useful context about things, states pass this to other states
  data -> updated data passed from the statemachine
  """
  def enter(self, ctx: Dict[str: Any], **data: Any) -> None:
    """
    Called when the FSM enters this state.
    Initialise anything such as timers, counters, variables, etc.
    """   
    ...
  
  def exit(self, ctx: Dict[str: Any]) -> None:
    """
    Called when the FSM exits this state.
    Optional cleanup.
    """
    ...
  
  def update(self, ctx: Dict[str: Any], **data: Any) -> Optional[Transition]:
    """
    Called periodically (e.g., every frame / loop), you can pass new arguments/cfg into the state.
    May return a transition.
    """
    return None

  def on_event(self, ctx: Dict[str: Any], event: str, **data: Any) -> Optional[Transition]:
    """
    Event handler (Can be used to abruptly change).
    If not used, just return None.
    """
    ...

  def guard(self, ctx: Dict[str: Any], target: Type["State"], **data: Any) -> bool:
    """
    Called when the FSM attempts to exit, ensure that the FSM doesn't exit a prolonged state (e.g. ball hiding).
    If unused, just return true.
    """
    ...

  def __str__(self) -> str:
    return self.__class__.__name__
