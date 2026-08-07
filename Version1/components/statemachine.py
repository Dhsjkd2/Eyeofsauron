from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from time import time
from typing import Any, Deque, Dict, List, Optional, Tuple, Type, Union
from threading import Lock
import asyncio
from .state import State, Transition, DataStruct
from .line_avoidance import apply_line_avoidance

__all__ = ["StateMachine"]

@dataclass
class StateHistory:
    state_name: str
    data: Dict[str: Any] | None

class StateMachine:
    """
    Lightweight FSM implementation
    - ctx: shared mutable dict for state data
    - history: bounded deque of recent states (name + data)
    - 
    """
    def __init__(self, initial: Type["State"], *, ctx: Optional[Dict[str: Any]] = None, history_len: int=10, robot=None) -> None:
        #self.ctx: Dict[str, Any] = ctx or {}
        self.history: Deque[StateHistory] = deque(maxlen=history_len)
        self._state: State = initial()
        self._record_history(self._state.__class__.__name__, None)
        if 'output_struct' not in robot:
            raise AttributeError("Couldn't find output struct in the data struct")
        if 'data_lock' not in robot:
            raise AttributeError("Did not create or pass a mutex for the main robot struct")
        if 'data_channel' not in robot:
            raise AttributeError("Did not initialise comm port")
        self.output = robot['output_struct']
        self.data_lock = robot['data_lock']
        self.channel = robot['data_channel']
        self.tasks = [self.fsm_update_task]
        self.ctx = robot
        self._state.enter(self.ctx)

    @property
    def state(self) -> State:
        return self._state
    
    # ---- Public API ----
    def dispatch(self, event: str, **data: Any) -> None:
        """
        Inserts an external event into the FSM. If the handler returns a Transition,
        perform it (with guard function)
        """    
        trans = self._state.on_event(self.ctx, event, **data)
        if isinstance(trans, Transition):
            self._transition(trans)

    def update(self, **data: Any) -> None:
        """Updates the current state, may return a transition"""
        trans = self._state.update(self.ctx, **data)
        if isinstance(trans, Transition):
            self._transition(trans)
        self._apply_line_avoidance()
    
    def last_state(self, x: int = 0) -> List[str]:
        """Returns the names of the last x states (most recent)"""
        return [h.state_name for h in list(self.history)[-x:]]
    
    def jump(self, target: Type["State"], **data: Any) -> None:
        """Forces a transition (still uses guard function)"""
        self._transition(Transition(target=target, data=data))

    def revert(self, steps: int = 1, *, use_guard: bool = False, reenter_data: bool = True) -> bool:
        """
        Jumps back 'steps' states in history.
        - use_guard=False: bypass guard function check
        - reenter_data=True: calls target.enter() with the original data
        Returns True on success, False if not enough history or guard blocks
        """
        if steps < 1:
            return False
        if len(self.history) <= steps:
            return False
        
        try:
            self._state.exit(self.ctx)
        except Exception:
            pass

        items = list(self.history)
        target_entry = items[-1 - steps]

        data = target_entry.data or {}
        if use_guard and not self._state.guard(self.ctx, target_entry.state_cls, **data):
            return False
        
        for _ in range(steps):
            self.history.pop()

        self._state = target_entry.state_cls()
        if reenter_data:
            self._state.enter(self.ctx, **data)
        else: 
            self._state.enter(self.ctx)
        # Note: do NOT append to history (we are reverting)
        return True
    
    def revert_to(self, target: Union[str, Type[State]], *, use_guard: bool = False, reenter_data: bool = True, from_latest: bool = True) -> bool:
        """
        Revert directly to the last occurrence of "target" (name or class)
        If from_latest=False, goes to the earliest occurrence in history
        Note: Not yet implemented
        """
        ...
    
    def dump_history(self) -> str:
        def _fmt_val(v):
            if isinstance(v, float):   return f"{v:.2f}"
            if isinstance(v, bool):    return "1" if v else "0"
            if v is None:              return "None"
            s = str(v)
            return s if len(s) <= 18 else s[:15] + "…"

        def _compact(d: Optional[dict]) -> str:
            if not d: return ""
            # show up to 3 k=v pairs, short and sweet
            items = []
            for i, (k, v) in enumerate(d.items()):
                if i >= 3: 
                    items.append("…")
                    break
                items.append(f"{k}={_fmt_val(v)}")
            inner = ",".join(items)
            return f"({inner})" if inner else ""

        pieces = []
        for h in self.history:
            name = getattr(h, "state_name", str(h))
            data = getattr(h, "data", None)
            pieces.append(f"{name}{_compact(data)}")

        return " -> ".join(pieces) if pieces else "<no history>"


    # ---- Private/Internal API ----

    def _apply_line_avoidance(self) -> None:
        """Clamps whatever movement command the active state just produced so it
        doesn't carry the robot across a detected boundary line, regardless of
        which state is running. Skipped entirely while the robot has the ball
        captured (ball_front or ball_back) - that's the only condition that
        neglects line avoidance, so the robot is free to cross the line to score
        rather than getting held up in front of the goal."""
        with self.data_lock:
            cmd = self.output.output
            line_points = self.output.vision_line_points
            if cmd is None or not line_points:
                return
            if self.output.ball_front or self.output.ball_back:
                return
            cmd.move_dir, cmd.move_pwr = apply_line_avoidance(
                cmd.move_dir, cmd.move_pwr, line_points
            )

    def _record_history(self, name: str, data: Dict[str: Any] | None) -> None:
        self.history.append(StateHistory(state_name=name, data=data))

    def _transition(self, trans: Transition) -> None:
        if trans.target is None:
            return
        target_cls = trans.target
        data = trans.data or {}

        if not self._state.guard(self.ctx, target_cls, **data):
            return
        
        self._state.exit(self.ctx)
        self._state = target_cls()
        self._record_history(self._state.__class__.__name__, data)
        self._state.enter(self.ctx, **data)

    async def fsm_update_task(self):
        try:
            while True:
                self.update()
                self.channel.notify_tx_helper()
                await asyncio.sleep(0.033)  # ~30 Hz, matches camera frame rate
        except asyncio.CancelledError:
            ...

