from __future__ import annotations
from typing import Any, Dict, Optional
from .state import State, Transition, DataStruct, GoalData, RobotPos
import proto.camera_data_pb2 as cam_data
import math
import time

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
        def floating(v):
            try:
                return float(v)
            except Exception:
                return 0.0
        # validate CTX
        if not ctx:
            raise Warning("Global data struct not passed in")
        if 'output_struct' not in ctx:
            raise AttributeError("Cannot find global data struct")
        if 'data_lock' not in ctx:
            raise AttributeError("Cannot find global data lock")
        # else grab the data from it
        data_lock = ctx['data_lock']
        data_struct = ctx['output_struct']
        # logic here-stationary ball assumption.

        #GOAL TRACKING
        homegoal = 1 #(1: blue, 2: yellow)
        #Default
        movedir = -1.0
        xcomp = 0.0
        ycomp = 0.0
        direction = 0.0
        bluedir = 0.0
        yellowdir = 0.0
        yaw = 0.0

        with data_lock:
            ball_dist = data_struct.ball_dist
            ball_dir = data_struct.ball_dir
            yellowdir = floating(data_struct.goal_yellow)
            bluedir = floating(data_struct.goal_blue)
            #yellowgoal = data_struct.yellow_goal.found
            #bluegoal = data_struct.blue_goal.found

        #Converting Ball Direction
        ball_dir = (ball_dir-90) % 360  
        if ball_dir > 180:
            direction = (360-ball_dir)
        else: 
            direction = -(ball_dir)

        #Setting Yaw
        if homegoal == 1:
            goalyaw = bluedir
        if homegoal == 2:
            goalyaw = yellowdir
        
        #if the ball is in the capture zone
        if ball_dist<200 and -15 < direction <25 and data_struct.ball_exists:
            yaw = (goalyaw-180) % 360 #set yaw to goal
            pidtarget = 0 #set pid target to goal
            ballcaptured = 1 
            direction = float(0.0) #move directly forward in direction of goal
        else:
            yaw= float(0.0) #yaw is directly forward
            pidtarget = 1 #pid target is to robot
            ballcaptured = -1
        
        #orbiting constant 
        if abs(ball_dist)>700:
            ball_dist = 700
        else:
            ball_dist = abs(ball_dist)
        constant = 1.0 + 1.2 * math.exp(- ball_dist / 800.0) 
        movedir = (direction*constant)

        #direction of movement
        if movedir <= -180:
            movedir = 360-abs(movedir) 

        elif movedir > 180:
            movedir = -abs(360-movedir)

        if data_struct.ball_exists: x=1 
        else: x=0
        
        print("ball exists", x, "direction:", round(direction, 2),"ball_dist:", round(ball_dist, 2),"Movedir: ", round(movedir, 2),"yaw: ", round(yaw,2), "ball captured: ", ballcaptured)

        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = movedir if data_struct.ball_exists else float(-1.0) #if you can't see the ball just move forward?
            data_struct.output.move_pwr = float(0.9) #if data_struct.ball_exists else 0.0
            data_struct.output.x_comp = xcomp 
            data_struct.output.y_comp = ycomp
            data_struct.output.PID_target = pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = float(0.0) # set your targets yaw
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

class EE(State):
    """As the name suggests, this state is for Daniel's EE testing purposes only"""
    """If this is used during competition, expect dire consequences"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: 
        if not ctx:
            raise Warning("Global data struct not passed in")
        if 'output_struct' not in ctx:
            raise AttributeError("Cannot find global data struct")
        if 'data_lock' not in ctx:
            raise AttributeError("Cannot find global data lock")
        # else grab the data from it
        data_lock = ctx['data_lock']
        data_struct = ctx['output_struct']

        
        
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: return True