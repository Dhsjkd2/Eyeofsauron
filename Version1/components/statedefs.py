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

__all__ = ["Orbit_AggressiveAttack", "PassiveAttack","DirectCapture_AggressiveAttack", "Adaptive_AggressiveAttack"]

class Orbit_AggressiveAttack(State):
    def enter(self, ctx, **data) -> None: #function that initialise a state before actually running it
        self.xcomp = 0.0
        self.ycomp = 0.0
        self.ball_dir = 0.0
        self.ball_dist = 0.0
        self.target_yellow = False
        self.target_blue = False
        self.bluedir = 0.0
        self.yellowdir = 0.0
        self.bluedist = 0.0
        self.yellowdist = 0.0
        self.targetyaw = 0.0
        self.ball_front = False
        self.ball_back = False
        self.bluegoal_found = False
        self.yellowgoal_found = False
        self.pidtarget = 0
        self.move_pwr = 0.0
        self.movedir = 0.0
        self.dribbler_pwr = 0.0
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
            self.yellowdist = floating(data_struct.goal_yellow.dist)
            self.bluedist = floating(data_struct.goal_blue.dist)
            self.ball_front = data_struct.ball_front #Ball in front dribbler
            self.ball_back = data_struct.ball_back #Ball in back dribbler
            self.target_yellow = data_struct.target_yellow #Button pressed for yellow
            self.target_blue = data_struct.target_blue #Button pressed for blue
            self.yellowgoal_found = data_struct.goal_yellow.found #yellow goal is found
            self.bluegoal_found = data_struct.goal_blue.found #blue goal is found

        #Goal Movement Direction
        def goaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldir = yellowdir
            elif target_blue and bluegoal_found:
                goaldir = bluedir
            else:
                goaldir = float(0.0)
            return goaldir

        #Goal Movement Distance
        def goaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldist = yellowdist
            elif target_blue and bluegoal_found:
                goaldist = bluedist
            else:
                goaldist = float(0.0)
            return goaldist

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
        if self.ball_back:
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
            self.pidtarget = 0

            #Ball hiding before goal:
            self.targetyaw = float(180.0)
            self.move_pwr = float(0.6)
            self.dribbler_pwr = float(0.8)

            #If close to the goal, switch back to front attack
            if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 1000:
                self.targetyaw = float(0.0)
                self.move_pwr = float(0.4)

                if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 200:
                    self.dribbler_pwr = float(0.0)
                else:
                    self.dribbler_pwr = float(0.8)


        elif self.ball_front:
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
            self.pidtarget = 0

            #Ball hiding before goal
            self.targetyaw = float(0.0)
            self.dribbler_pwr = float(0.8)
            self.move_pwr = float(0.6)

            #If close to the goal, switch back to front attack
            if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 8000:
                self.targetyaw = float(0.0)
                self.move_pwr = float(0.6)
                self.targetyaw = float(180.0)

                if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 200:
                    self.dribbler_pwr = float(0.0)
                else:
                    self.dribbler_pwr = float(0.8)

        #---NOT CAPTURED BALL---
        else:
            self.targetyaw= float(0.0)
            self.pidtarget = 1 #Set pid target to ball
            self.movedir = ball_movedir(self.ball_dir, self.ball_dist)
            self.dribbler_pwr = float(0.8)
            self.movepwr = float(0.6)

        print(f"[Movedir: {self.movedir}]",
              f"[Ball Exists]" if data_struct.ball_exists else "[Ball Does Not Exist]",
              f"[Ball dir: {self.ball_dir}]",
              f"[Ball dist: {self.ball_dist}]",
              f"[yaw: {self.targetyaw}]",
              f"[goal dir: {goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[goal dist: {goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[target yellow]" if self.target_yellow else "[target blue]" if self.target_blue else "[not targeting any goal]",
              f"[ball_back]" if self.ball_back else "[ball_front]" if self.ball_front else "[ball not captured]")
        
        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = self.movedir
            data_struct.output.move_pwr = float(0.6) if data_struct.ball_front or data_struct.ball_exists else float(0.0)
            data_struct.output.x_comp = self.xcomp 
            data_struct.output.y_comp = self.ycomp
            data_struct.output.PID_target = self.pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = self.targetyaw
            data_struct.output.dribbler_speed = self.dribbler_pwr

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True #checks if you are allowed to exit a state

class DirectCapture_AggressiveAttack(State):
    def enter(self, ctx, **data) -> None: #function that initialise a state before actually running it
        self.xcomp = 0.0
        self.ycomp = 0.0
        self.ball_dir = 0.0
        self.ball_dist = 0.0
        self.target_yellow = False
        self.target_blue = False
        self.bluedir = 0.0
        self.yellowdir = 0.0
        self.bluedist = 0.0
        self.yellowdist = 0.0
        self.targetyaw = 0.0
        self.ball_front = False
        self.ball_back = False
        self.bluegoal_found = False
        self.yellowgoal_found = False
        self.pidtarget = 0
        self.move_pwr = 0.0
        self.movedir = 0.0
        self.current_yaw = 0.0
        self.dribbler_pwr = float(0.8)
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
            self.yellowdist = floating(data_struct.goal_yellow.dist)
            self.bluedist = floating(data_struct.goal_blue.dist)
            self.ball_front = data_struct.ball_front #Ball in front dribbler
            self.ball_back = data_struct.ball_back #Ball in back dribbler
            self.target_yellow = data_struct.target_yellow #Button pressed for yellow
            self.target_blue = data_struct.target_blue #Button pressed for blue
            self.yellowgoal_found = data_struct.goal_yellow.found #yellow goal is found
            self.bluegoal_found = data_struct.goal_blue.found #blue goal is found
            self.current_yaw = floating(data_struct.yaw)

        #Goal Movement Direction
        def goaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldir = yellowdir
            elif target_blue and bluegoal_found:
                goaldir = bluedir
            else:
                goaldir = float(0.0)
            return goaldir
        
        #Goal Movement Distance
        def goaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldist = yellowdist
            elif target_blue and bluegoal_found:
                goaldist = bluedist
            else:
                goaldist = float(0.0)
            return goaldist
        

        #---CAPTURED BALL---
        if self.ball_back:
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
            self.pidtarget = 0

            #Ball hiding before goal:
            self.targetyaw = float(180.0)
            self.move_pwr = float(0.6)
            self.dribbler_pwr = float(0.8)

            #If close to the goal, switch back to front attack
            if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 1000:
                self.targetyaw = float(0.0)
                self.move_pwr = float(0.4)

                if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 200:
                    self.dribbler_pwr = float(0.0)
                else:
                    self.dribbler_pwr = float(0.8)


        elif self.ball_front:
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
            self.pidtarget = 0

            #Ball hiding before goal
            self.targetyaw = float(0.0)
            self.dribbler_pwr = float(0.8)
            self.move_pwr = float(0.6)

            #If close to the goal, switch back to front attack
            if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 8000:
                self.targetyaw = float(0.0)
                self.move_pwr = float(0.6)
                self.targetyaw = float(180.0)

                if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 200:
                    self.dribbler_pwr = float(0.0)
                else:
                    self.dribbler_pwr = float(0.8)
            

        #---NOT CAPTURED BALL---
        elif data_struct.ball_exists:
            self.pidtarget = 1 #Set pid target to ball
            self.move_pwr = float(0.6)
            self.movedir = self.ball_dir
            self.dribbler_pwr = float(0.8)

            angle_from_front = self.ball_dir % 360
            angle_from_front = min(angle_from_front, 360 - angle_from_front)
            if angle_from_front <= 90:
                self.targetyaw = self.ball_dir  # capture with the front dribbler
            else:
                self.targetyaw = (self.ball_dir + 180) % 360  # capture with the back dribbler

        else:
            self.move_pwr = float(0.0)
            self.movedir = 0.0
            self.targetyaw = 0.0
            self.dribbler_pwr = float(0.8)

        print(f"[Movedir: {self.movedir}]",
              f"[Ball Exists]" if data_struct.ball_exists else "[Ball Does Not Exist]",
              f"[Ball dir: {self.ball_dir}]",
              f"[Ball dist: {self.ball_dist}]",
              f"[target yaw: {self.targetyaw}]",
              f"[goal dir: {goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[goal dist: {goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[target yellow]" if self.target_yellow else "[target blue]" if self.target_blue else "[not targeting any goal]",
              f"[ball_back]" if self.ball_back else "[ball_front]" if self.ball_front else "[ball not captured]")
        
        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = self.movedir
            data_struct.output.move_pwr = self.move_pwr
            data_struct.output.x_comp = self.xcomp
            data_struct.output.y_comp = self.ycomp
            data_struct.output.PID_target = self.pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = float(self.targetyaw) % 360
            data_struct.output.dribbler_speed = self.dribbler_pwr

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True #checks if you are allowed to exit a state

class Adaptive_AggressiveAttack(State):
    """Orbits (curved close-in) with the front dribbler when the ball is roughly in front, and
    orbits with the back dribbler (mirrored approach) when it's roughly behind. Same capture-zone
    scoring/goal logic as the other two aggressive-attack states."""
    def enter(self, ctx, **data) -> None: #function that initialise a state before actually running it
        self.xcomp = 0.0
        self.ycomp = 0.0
        self.ball_dir = 0.0
        self.ball_dist = 0.0
        self.target_yellow = False
        self.target_blue = False
        self.bluedir = 0.0
        self.yellowdir = 0.0
        self.bluedist = 0.0
        self.yellowdist = 0.0
        self.targetyaw = 0.0
        self.ball_front = False
        self.ball_back = False
        self.bluegoal_found = False
        self.yellowgoal_found = False
        self.pidtarget = 0
        self.move_pwr = 0.0
        self.movedir = 0.0
        self.dribbler_pwr = 0.8
        self.capturing_back = False  # which dribbler the not-captured orbit is currently presenting; persists across ticks for hysteresis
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
            self.yellowdist = floating(data_struct.goal_yellow.dist)
            self.bluedist = floating(data_struct.goal_blue.dist)
            self.ball_front = data_struct.ball_front #Ball in front dribbler
            self.ball_back = data_struct.ball_back #Ball in back dribbler
            self.target_yellow = data_struct.target_yellow #Button pressed for yellow
            self.target_blue = data_struct.target_blue #Button pressed for blue
            self.yellowgoal_found = data_struct.goal_yellow.found #yellow goal is found
            self.bluegoal_found = data_struct.goal_blue.found #blue goal is found

        #Goal Movement Direction
        def goaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldir = yellowdir
            elif target_blue and bluegoal_found:
                goaldir = bluedir
            else:
                goaldir = float(0.0)
            return goaldir

        #Goal Movement Distance
        def goaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldist = yellowdist
            elif target_blue and bluegoal_found:
                goaldist = bluedist
            else:
                goaldist = float(0.0)
            return goaldist

        #Constants for Orbit
        dist_const=400
        mag_const=1.6

        #Ball Movement Direction (curved close-in approach, used when the ball is in front)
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
        #ball in front
        if self.ball_front:
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
            self.pidtarget = 0

            #Ball hiding before goal:
            self.targetyaw = 180.0
            self.move_pwr = 0.6
            self.dribbler_pwr = 0.8

            #If close to the goal, switch back to front attack
            if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 800:
                self.targetyaw = 0.0
                self.move_pwr = 0.4

                if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 1000:
                    self.dribbler_pwr = 0.0
                else:
                    self.dribbler_pwr = 0.8

         #ball in back
        elif self.ball_back:
            self.movedir = goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
            self.pidtarget = 0

            #Ball hiding before goal
            self.targetyaw = 0.0
            self.dribbler_pwr = 0.8
            self.move_pwr = 0.6

            #If close to the goal, switch back to front attack
            if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 1000:
                self.targetyaw = 180.0
                self.move_pwr = 0.6

                if goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 300:
                    self.dribbler_pwr = 0.0
                else:
                    self.dribbler_pwr = 0.8

        #---NOT CAPTURED BALL: curved orbit approach, front dribbler or back dribbler depending on
        elif data_struct.ball_exists:
            self.pidtarget = 1
            self.move_pwr = 0.6
            self.dribbler_pwr = 0.8

            angle_from_front = self.ball_dir % 360
            angle_from_front = min(angle_from_front, 360 - angle_from_front)

            CAPTURE_HYSTERESIS_DEG = 5  # needs field calibration, same as the orbit constants above
            if self.capturing_back:
                if angle_from_front < 90 - CAPTURE_HYSTERESIS_DEG:
                    self.capturing_back = False
            else:
                if angle_from_front > 90 + CAPTURE_HYSTERESIS_DEG:
                    self.capturing_back = True

            if not self.capturing_back:
                #Ball in front
                self.movedir = ball_movedir(self.ball_dir, self.ball_dist)
                self.targetyaw = self.ball_dir
            else:
                #Ball behind
                effective_dir = (self.ball_dir + 180) % 360
                self.movedir = (ball_movedir(effective_dir, self.ball_dist) + 180) % 360
                self.targetyaw = effective_dir

        elif not data_struct.ball_exists and not (self.ball_front or self.ball_back):
            self.move_pwr = 0.6
            self.movedir = 180.0
            self.targetyaw = 0.0
            self.dribbler_pwr = 0.8

        print(f"[Ball Exists]" if data_struct.ball_exists else "[Ball Does Not Exist]",
              f"[target yaw: {self.targetyaw}]",
              f"[goal dir: {goaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[goal dist: {goaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[target yellow]" if self.target_yellow else "[target blue]" if self.target_blue else "[not targeting any goal]",
              f"[ball_back]" if self.ball_back else "[ball_front]" if self.ball_front else "[ball not captured]")

        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = float(self.movedir)
            data_struct.output.move_pwr = float(self.move_pwr)
            data_struct.output.x_comp = self.xcomp
            data_struct.output.y_comp = self.ycomp
            data_struct.output.PID_target = self.pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = float(self.targetyaw) % 360
            data_struct.output.dribbler_speed = float(self.dribbler_pwr)

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True #checks if you are allowed to exit a state

class PassiveAttack(State):
    def enter(self, ctx, **data) -> None: #function that initialise a state before actually running it
        self.xcomp = 0.0
        self.ycomp = 0.0
        self.ball_dir = 0.0
        self.ball_dist = 0.0
        self.target_yellow = False
        self.target_blue = False
        self.bluedir = 0.0
        self.yellowdir = 0.0
        self.bluedist = 0.0
        self.yellowdist = 0.0
        self.targetyaw = 0.0
        self.ball_front = False
        self.ball_back = False
        self.bluegoal_found = False
        self.yellowgoal_found = False
        self.pidtarget = 0
        self.move_pwr = 0.0
        self.movedir = 0.0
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
            self.yellowdist = floating(data_struct.goal_yellow.dist)
            self.bluedist = floating(data_struct.goal_blue.dist)
            self.ball_front = data_struct.ball_front #Light gate does not detect ball
            self.ball_back = data_struct.ball_back #Light gate detects ball in the front dribbler
            self.target_yellow = data_struct.target_yellow #Button pressed for yellow
            self.target_blue = data_struct.target_blue #Button pressed for blue
            self.yellowgoal_found = data_struct.goal_yellow.found #yellow goal is found
            self.bluegoal_found = data_struct.goal_blue.found #blue goal is found

        #Goal Movement Direction
        def attackgoaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldir = yellowdir
            elif target_blue and bluegoal_found:
                goaldir = bluedir
            else:
                goaldir = 0.0
            return goaldir
        
        def attackgoaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldist = yellowdist
            elif target_blue and bluegoal_found:
                goaldist = bluedist
            else:
                goaldist = float(0.0)
            return goaldist

        def defencegoaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldir = bluedir
            elif target_blue and bluegoal_found:
                goaldir = yellowdir
            else:
                goaldir = 0.0
            return goaldir
        
        def defencegoaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found):
            if target_yellow and yellowgoal_found:
                goaldist = bluedist
            elif target_blue and bluegoal_found:
                goaldist = yellowdist
            else:
                goaldist = 0.0
            return goaldist
        
        def passivemovedir(ball_dir, ball_dist, defencegoaldist, defencegoaldir):
            a = ball_dist
            b = defencegoaldist
            def angle_between(d1, d2):
                diff = abs(d1 - d2) % 360
                return min(diff, 360 - diff)
            c = math.sqrt(a**2 + b**2 - 2*a*b*math.cos(math.radians(angle_between(ball_dir, defencegoaldir))))
            if b == 0 or c == 0:
                return ball_dir
            cos_val = max(-1.0, min(1.0, (b**2 + c**2 - a**2) / (2 * b * c)))
            angle_offset = math.degrees(math.acos(cos_val))
            return (ball_dir + angle_offset) % 360 if ball_dir < 180 else (ball_dir - angle_offset) % 360
        
        #Ball Movement Direction
        def ball_movedir(ball_dir, ball_dist):
            dist_const=400
            mag_const=1.6
            ball_dist = min(abs(ball_dist), dist_const)
            if ball_dir > 180:
                ball_dir = -(360-ball_dir)
            else: 
                ball_dir = ball_dir
            magnitude = mag_const + (dist_const - ball_dist) / dist_const
            move_dir = ball_dir * magnitude  
            return (move_dir) % 360
        
        #If the ball is in a certain radius of the goal:
        if defencegoaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 1600:
            #If Ball is close become an aggressive attacker. 
            if self.ball_dist < 250:
                if self.ball_back:
                    self.pidtarget = 0 
                    self.movedir = attackgoaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found) #move directly forward in direction of goal
                else:
                    self.pidtarget = 1
                    self.movedir = ball_movedir(self.ball_dir, self.ball_dist)
            #If ball is not close, become place between goal and bot
            else:
                self.pidtarget = 1
                self.movedir = passivemovedir(self.ball_dir, self.ball_dist, defencegoaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found), defencegoaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found))
        else:
            self.movedir = defencegoaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found)


        print(f"[Movedir: {self.movedir}]",
              f"[Ball dir: {self.ball_dir}]",
              f"[Ball dist: {self.ball_dist}]",
              f"[yaw: {self.targetyaw}]",
              f"[yellow dist: {self.yellowdist}]",
              f"[dgoal dir: {defencegoaldir(self.target_yellow, self.target_blue, self.yellowdir, self.bluedir, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[dgoal dist: {defencegoaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found)}]",
              f"[target yellow]" if self.target_yellow else "[target blue]" if self.target_blue else "[not targeting any goal]",
              f"[ball_back]" if self.ball_back else "[ball_front]" if self.ball_front else "[ball not captured]")
        
        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = self.movedir
            data_struct.output.move_pwr = float(0.6) if data_struct.ball_back or data_struct.ball_exists else float(0.0)
            data_struct.output.x_comp = self.xcomp 
            data_struct.output.y_comp = self.ycomp
            data_struct.output.PID_target = self.pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = float(-1.0)
            data_struct.output.desired_yaw = float(0.0) 
            data_struct.output.dribbler_speed = (float(0.0) if 0 < attackgoaldist(self.target_yellow, self.target_blue, self.yellowdist, self.bluedist, self.yellowgoal_found, self.bluegoal_found) < 600
                                                  else float(0.8))

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True

