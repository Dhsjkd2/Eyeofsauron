from __future__ import annotations
from dataclasses import dataclass, field, asdict, replace
from typing import Any, Dict, Optional, Type

"""
Input data format:
{
    "has_ball": bool
    "ball_exists": bool
    "ball_dir": float
    "ball_dist": float
    "line_dir": float
    "line_dist": float
    "goal_yellow" : {"dir": float, "found": bool}
    "goal_blue" : {"dir": float, "found": bool}
    "pos" : {"x": float, "y": float}
}
"""
@dataclass
class GoalData:
  dir: Optional[float] = None
  found: bool = False

@dataclass
class RobotPos:
  x: float = 0.0
  y: float = 0.0

@dataclass
class DataStruct:
  # ---- robot info ----
  buttons: bytes = '\xFF'
  yaw: float = 0.0
  has_ball: bool = False
  ball_exists: bool = False
  ball_dir: Optional[float] = None
  ball_dist: float = float("inf")
  line_dir: Optional[float] = None
  line_dist: Optional[float] = None
  goal_yellow: GoalData = field(default_factory=GoalData)
  goal_blue: GoalData = field(default_factory=GoalData)
  pos: RobotPos = field(default_factory=RobotPos)
  # ---- command output ----
  move_direction: float = -1.0
  move_power: float = 0.0
  move_x_c: float = 0.0
  move_y_c: float = 0.0

  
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
