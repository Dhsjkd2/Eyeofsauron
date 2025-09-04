from __future__ import annotations
from typing import Any, Dict, Optional
from .state import State, Transition, DataStruct, GoalData, RobotPos
import proto.camera_data_pb2 as cam_data
import math

# Helper stuff

"""
ctx:
{'data_struct': global_data_struct, 'data_lock': global_data_lock}
data:
 - What states pass to each other
"""

__all__ = ["NeutralState", "ChaseState", "OrbitState", "StrikingState", "TracingState", "PushingState", "Testing", "DoNothing"]

# States general

class NeutralState(State):
    """Return to the nearest neutral point and just wait"""
    def enter(self, ctx, **data) -> None: return None
    def exit(self, ctx) -> None: return None
    def update(self, ctx, **data) -> Optional[Transition]: 
        ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: 
        """When start button pressed"""
        ...
    def guard(self, ctx, target: type[State], **data) -> bool: return True

# States attack

class ChaseState(State):
    """If ball is not captured and is quite far away, move straight to it as fast as possible"""
    def enter(self, ctx, **data) -> None: return None
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: 
        ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True

class OrbitState(State):
    """If ball is not captured and robot is close enough, attempt to capture it"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: ...

class StrikingState(State):
    """Once ball possession is acquired, score!"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: ...

# States defence

class TracingState(State):
    """When ball is not close enough yet, trace the ball"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: ...

class PushingState(State):
    """When the ball is close enough, push it away"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: ...

# States testing

class Testing(State):
    def enter(self, ctx, **data) -> None: 
        try:
            from .buttons import ButtonsEvent
            self.button_commands = ButtonsEvent(cmd=None)
        except Exception as e:
            print(f"Failed to import buttons in state, cannot decode switches. Error: {e}")
        return None
    def exit(self, ctx) -> None: return None
    def update(self, ctx, **data) -> Optional[Transition]:
        # validate CTX
        if not ctx:
            raise Warning("Global data struct not passed in")
        if 'data_struct' not in ctx:
            raise AttributeError("Cannot find global data struct")
        if 'data_lock' not in ctx:
            raise AttributeError("Cannot find global data lock")
        # else grab the data from it
        data_lock = ctx['data_lock']
        data_struct = ctx['data_struct']
        
        with data_lock:
            # check buttons states
            self.button_commands = ctx['buttons'].decode_buttons(data_struct.buttons)
            if not self.button_commands.cmd:
                # ignore if no commands (none)
                for command in self.button_commands.cmd:
                    ...

            # set movement command
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = float(data_struct.ball_dir) if (float(data_struct.ball_dir) != -1.0) else -1.0
            data_struct.output.move_pwr = 0.4
            data_struct.output.x_comp = 0.4 * float(math.sin(math.radians(data_struct.ball_dir))) if (float(data_struct.output.move_dir) != -1.0) else 0.0
            data_struct.output.y_comp = 0.4 * float(math.cos(math.radians(data_struct.ball_dir))) if (float(data_struct.output.move_dir) != -1.0) else 0.0
            data_struct.output.PID_target = 1
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True

class DoNothing(State):
    """As the name suggests, this state does literally nothing"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: return True