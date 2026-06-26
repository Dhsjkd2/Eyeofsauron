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

__all__ = ["NeutralState", "ChaseState", "OrbitState", "StrikingState", "TracingState", "AggressiveAttackV1", "AggressiveAttackV2", "Passive_Attack", "DoNothing"]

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

class AggressiveAttackV1(State):
    def enter(self, ctx, **data) -> None: #function that initialise a state before actually running it
        self.ball_movedir = -1.0
        self.movedir_smooth = -1.0
        self.xcomp = 0.0
        self.ycomp = 0.0
        self.direction = 0.0
        self.ball_dir = 0.0
        self.ball_dist = 0.0
        self.target_yellow = False
        self.target_blue = True
        self.bluedir = 0.0
        self.yellowdir = 0.0
        self.goal_yaw = 0.0
        self.yaw = 0.0
        self.ball_front = False
        self.ball_back = False
        self.xcomp = 0
        self.ycomp = 0
        self.bluegoal_found = False
        self.yellowgoal_found = False
        self.pidtarget = 0
        self.ball_front_entry_time = None
        self.pause_duration = 1  # seconds to pause before attacking; tuned via full-FSM simulation
        self.pausing = False
        self.front_state = 'orbit'  # 'orbit' | 'pause' | 'attack'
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

        with data_lock:
            self.ball_dist = floating(data_struct.ball_dist)
            self.ball_dir = floating(data_struct.ball_dir)
            self.yellowdir = floating(data_struct.goal_yellow.dir)
            self.bluedir = floating(data_struct.goal_blue.dir)
            self.ball_front = data_struct.ball_front #Light gate does not detect ball
            self.ball_back = data_struct.ball_back #Light gate detects ball in the front dribbler
            self.target_yellow = False # HARDCODED FOR TESTING #self.target_yellow = data_struct.target_yellow #Button pressed for yellow
            self.target_blue = True # HARDCODED FOR TESTING #self.target_blue = data_struct.target_blue #Button pressed for blue
            self.yellowgoal_found = data_struct.goal_yellow.found #yellow goal is found
            self.bluegoal_found = data_struct.goal_blue.found #blue goal is found

        #Goal Movement Direction
        def goaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldir = yellowdir
            elif target_blue and bluegoal_found:
                goaldir = bluedir
            else:
                goaldir = 0.0
            return goaldir
        
        #Constants for Orbit
        dist_const=400
        mag_const=1.6

        #Ball Movement Direction
        def ball_movedir(ball_dir, ball_dist):
            ball_dist = min(abs(ball_dist), dist_const)
            if ball_dir > 180:
                ball_dir = -(360-ball_dir)
            else: 
                ball_dir = ball_dir
            magnitude = mag_const + (dist_const - ball_dist) / dist_const
            move_dir = ball_dir * magnitude  
            return (move_dir) % 360
        
        #---CAPTURED BALL---
        #if the ball is in the capture zone- for some reason self.ball_back is when ball is captured
        if self.ball_back:
            self.pidtarget = 0 #set pid target to goal
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal

            #---STRIKING STATE---
            #TODO: no solenoid/kick signal in UndercarriageCMD proto yet, and goal distance isn't tracked
            #If the distance to the goal is small:
                #If the ball is in front dribbler
                    #If goal is not covered up, apply signal to solenoid to kick the ball.
                    #If goal is covered up, apply signal to dribbler to do curve shot (spin 180 degrees)
                #If the ball is in back dribbler:
                    #then just do curve shot.

        #---NOT CAPTURED BALL---
        else:
            self.pidtarget = 1 #Set pid target to ball
            self.movedir = ball_movedir(self.ball_dir, self.ball_dist)

        print(f"[Movedir: {self.movedir}]",
              f"[Ball dir: {self.ball_dir}]",
              f"[Ball dist: {self.ball_dist}]",
              f"[yaw: {self.yaw}]",
              f"[yellow dir: {self.yellowdir}]",
              f"[blue dir: {self.bluedir}]",
              f"[{self.front_state.upper()}{'(paused)' if self.pausing else ''}]",
              f"[target yellow]" if self.target_yellow else "[target blue]" if self.target_blue else "[not targeting any goal]",
              f"[ball_back]" if self.ball_back else "[ball_front]" if self.ball_front else "[ball not captured]")
        
        #print(f"aiming towards yellow" if self.target_yellow else "aiming towards blue" if self.target_blue else "not aiming towards any goal")

        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = self.movedir
            data_struct.output.move_pwr = float(0.6) if data_struct.ball_exists or data_struct.ball_front else float(0.0)
            data_struct.output.x_comp = self.xcomp 
            data_struct.output.y_comp = self.ycomp
            data_struct.output.PID_target = self.pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = float(0.0) 
            data_struct.output.dribbler_speed = float(0.8)

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True #checks if you are allowed to exit a state


# States testing

class AggressiveAttackV2(State):
    def enter(self, ctx, **data) -> None: #function that initialise a state before actually running it
        self.ball_movedir = -1.0
        self.movedir_smooth = -1.0
        self.xcomp = 0.0
        self.ycomp = 0.0
        self.direction = 0.0
        self.ball_dir = 0.0
        self.ball_dist = 0.0
        self.target_yellow = False
        self.target_blue = True
        self.bluedir = 0.0
        self.yellowdir = 0.0
        self.goal_yaw = 0.0
        self.yaw = 0.0
        self.ball_front = False
        self.ball_back = False
        self.xcomp = 0
        self.ycomp = 0
        self.bluegoal_found = False
        self.yellowgoal_found = False
        self.pidtarget = 0
        self.ball_front_entry_time = None
        self.pause_duration = 1
        self.pausing = False
        self.front_state = 'orbit' 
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

        with data_lock:
            self.ball_dist = floating(data_struct.ball_dist)
            self.ball_dir = floating(data_struct.ball_dir)
            self.yellowdir = floating(data_struct.goal_yellow.dir)
            self.bluedir = floating(data_struct.goal_blue.dir)
            self.ball_front = data_struct.ball_front #Light gate does not detect ball
            self.ball_back = data_struct.ball_back #Light gate detects ball in the front dribbler
            self.target_yellow = False # HARDCODED FOR TESTING #self.target_yellow = data_struct.target_yellow #Button pressed for yellow
            self.target_blue = True # HARDCODED FOR TESTING #self.target_blue = data_struct.target_blue #Button pressed for blue
            self.yellowgoal_found = data_struct.goal_yellow.found #yellow goal is found
            self.bluegoal_found = data_struct.goal_blue.found #blue goal is found

        #Goal Movement Direction
        def goaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldir = yellowdir
            elif target_blue and bluegoal_found:
                goaldir = bluedir
            else:
                goaldir = 0.0
            return goaldir
        
        #Constants for Orbit
        angle_treshold = 30
        dist_const=200 
        mag_const=1.2

        #Ball Movement Direction
        def ball_movedir(ball_dir, ball_dist):
            if ball_dir < angle_treshold or ball_dir > 360 - angle_treshold:
                move_dir = ball_dir
            else:
                ball_dist = min(abs(ball_dist), dist_const)
                if ball_dir > 180:
                    ball_dir = -(360-ball_dir)
                else: 
                    ball_dir = ball_dir
                magnitude = mag_const + (dist_const - ball_dist) / dist_const
                move_dir = ball_dir * magnitude  
            return (move_dir) % 360
        
        #---CAPTURED BALL---
        #if the ball is in the capture zone and you can find a goal- for some reason self.ball_back is when ball is captured
        if self.ball_back and (self.target_yellow and self.yellowgoal_found or self.target_blue and self.bluegoal_found):
            self.pidtarget = 0 #set pid target to goal
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
            self.pausing = False
            self.front_state = 'orbit'
            self.ball_front_entry_time = None

            #---STRIKING STATE---
            #TODO: no solenoid/kick signal in UndercarriageCMD proto yet, and goal distance isn't tracked
            #If the distance to the goal is small:
                #If the ball is in front dribbler
                    #If goal is not covered up, apply signal to solenoid to kick the ball.
                    #If goal is covered up, apply signal to dribbler to do curve shot (spin 180 degrees)
                #If the ball is in back dribbler:
                    #then just do curve shot.

        #---NOT CAPTURED BALL---
        else:
            self.pidtarget = 1 
            ball_in_front = self.ball_dir >= 0 and (self.ball_dir < angle_treshold or self.ball_dir > 360 - angle_treshold)
            ball_clearly_in_orbit = self.ball_dir < 0 or (angle_treshold + 15 <= self.ball_dir <= 360 - angle_treshold - 15)

            if self.front_state == 'orbit':
                if ball_in_front:
                    self.front_state = 'pause'
                    self.ball_front_entry_time = time.time()
                self.pausing = False
                self.movedir = ball_movedir(self.ball_dir, self.ball_dist)

            elif self.front_state == 'pause':
                if not ball_in_front:
                    self.front_state = 'orbit'
                    self.pausing = False
                    self.movedir = ball_movedir(self.ball_dir, self.ball_dist)
                elif (time.time() - self.ball_front_entry_time) >= self.pause_duration:
                    self.front_state = 'attack'
                    self.pausing = False
                    self.movedir = self.ball_dir
                else:
                    self.pausing = True
                    self.movedir = self.ball_dir

            elif self.front_state == 'attack':
                if ball_clearly_in_orbit:
                    self.front_state = 'orbit'
                    self.pausing = False
                    self.movedir = ball_movedir(self.ball_dir, self.ball_dist)
                else:
                    self.pausing = False
                    self.movedir = self.ball_dir

        print(f"[Movedir: {self.movedir}]",
              f"[Ball dir: {self.ball_dir}]",
              f"[Ball dist: {self.ball_dist}]",
              f"[yaw: {self.yaw}]",
              f"[yellow dir: {self.yellowdir}]",
              f"[blue dir: {self.bluedir}]",
              f"[{self.front_state.upper()}{'(paused)' if self.pausing else ''}]",
              f"[target yellow]" if self.target_yellow else "[target blue]" if self.target_blue else "[not targeting any goal]",
              f"[ball_back]" if self.ball_back else "[ball_front]" if self.ball_front else "[ball not captured]")
        
        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = self.movedir
            data_struct.output.move_pwr = float(0.0) if self.pausing else (float(0.6) if data_struct.ball_exists or data_struct.ball_front else float(0.0))
            data_struct.output.x_comp = self.xcomp 
            data_struct.output.y_comp = self.ycomp
            data_struct.output.PID_target = self.pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = float(0.0) 
            data_struct.output.dribbler_speed = float(0.8)

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True #checks if you are allowed to exit a state

class Passive_Attack(State):
    def enter(self, ctx, **data) -> None: return None
    def exit(self, ctx) -> None: return None
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: return True

class DoNothing(State):
    """As the name suggests, this state does literally nothing"""
    def enter(self, ctx, **data) -> None: ...
    def exit(self, ctx) -> None: ...
    def update(self, ctx, **data) -> Optional[Transition]: ...
    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: ...
    def guard(self, ctx, target: type[State], **data) -> bool: return True