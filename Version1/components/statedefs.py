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
    def enter(self, ctx, **data) -> None: #function that initialise a state before actually running it
        try:
            from .buttons import ButtonsEvent
            self.button_commands = ButtonsEvent(cmd=None)
        except Exception as e:
            print(f"Failed to import buttons in state, cannot decode switches. Error: {e}")
        return None
    def exit(self, ctx) -> None: return None #function that checks if you are allowed to exit a state
    def update(self, ctx, **data) -> Optional[Transition]:
        # validate CTX
        if not ctx:
            raise Warning("Global data struct not passed in")
        if 'output_struct' not in ctx:
            raise AttributeError("Cannot find global data struct")
        if 'data_lock' not in ctx:
            raise AttributeError("Cannot find global data lock")
        # else grab the data from it
        data_lock = ctx['data_lock']
        data_struct = ctx['data_struct']
        # logic here
        ball_dist = 0
        ball_dir = -1

        with data_lock:
            ball_dist = data_struct.ball_dist
            ball_dir = data_struct.ball_dir
            yellowdir = data_struct.yellow_goal.dir
            yellowgoal = data_struct.yellow_goal.found
            bluedir = data_struct.blue_goal.dir
            bluegoal = data_struct.blue_goal.found

            
        
        
        #ALL CODE ASSUMES DIRECTION IS CORRECT
        direction = (ball_dir + 90) % 360

        constant = 1 - 0.15 * (1 - (ball_dir / 1000))
        direction = (direction + (ball_dir * constant) - ball_dir) % 360  # wrap safely
        """
            Orbit (A stationary Ball)
        1. Move x component of Ball
        2. Move y component of Ball - 100
        3. Move speed 0.4 if ball_dist <50cm, 0.8 if 50cm < ball dist < 1m, and 1 if ball dist >1m. W
        4. Wait
        4. Reorient towards goal-dir and move forward (goal dist-10) towards the goal 
        
        """
        if 85 < direction < 95:
            movedir = float(direction) if (float(ball_dir) != -1.0) else -1.0
            xcomp = 0.4 * float(math.cos(math.radians(direction))) if (direction != -1) else 0
            ycomp = 0.4 * float(math.sin(math.radians(direction))) if (direction != -1) else 0

        else:
            movedir = float((direction)) if (float(ball_dir) != -1.0) else -1.0
            xcomp = 0.4 * float(math.cos(math.radians(direction))) if (direction != -1) else 0
            ycomp = 0.4 * float(math.sin(math.radians(direction))) if (direction != -1) else 0


        print(round(direction, 2), round(ball_dir, 2), round(constant, 4))

        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = movedir
            data_struct.output.move_pwr = 0.1
            data_struct.output.x_comp = xcomp 
            data_struct.output.y_comp = ycomp
            data_struct.output.PID_target = 1
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = float(0.0) # set your target yaw
            data_struct.output.dribbler_speed = float(0.0) # set the dribbler speed from 0 to 1

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True #checks if you are allowed to exit a state

class DoNothing(State):
    """As the name suggests, this state does literally nothing"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: return True