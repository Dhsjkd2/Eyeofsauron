from __future__ import annotations
from typing import Any, Dict, Optional
from .state import State, Transition, DataStruct, GoalData, RobotPos
import proto.camera_data_pb2 as cam_data
from .pid import PID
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
                self.move_pwr = float(0.6)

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
                self.move_pwr = 0.6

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
            data_struct.output.dribbler_speed = float(0.8) #float(self.dribbler_pwr)

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]: return None
    def guard(self, ctx, target: type[State], **data) -> bool: return True #checks if you are allowed to exit a state

class PassiveAttack(State):

    DEFENCE_DISTANCE_FROM_GOAL = 500.0
    DEFENCE_POSITION_TOLERANCE = 30.0
    DEFENCE_MAX_PWR = 0.60

    DEFENCE_KP_X = 0.0015
    DEFENCE_KI_X = 0.0
    DEFENCE_KD_X = 0.0

    DEFENCE_KP_Y = 0.0015
    DEFENCE_KI_Y = 0.0
    DEFENCE_KD_Y = 0.0

    def enter(self, ctx, **data) -> None:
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

        self.defence_target_x = 0.0
        self.defence_target_y = 0.0
        self.defence_x_output = 0.0
        self.defence_y_output = 0.0

        self.horizontal_pid = PID(
            kp=self.DEFENCE_KP_X,
            ki=self.DEFENCE_KI_X,
            kd=self.DEFENCE_KD_X,
            output_limits=(-self.DEFENCE_MAX_PWR, self.DEFENCE_MAX_PWR),
            integral_limits=(-500.0, 500.0),
            derivative_alpha=0.20,
        )

        self.vertical_pid = PID(
            kp=self.DEFENCE_KP_Y,
            ki=self.DEFENCE_KI_Y,
            kd=self.DEFENCE_KD_Y,
            output_limits=(-self.DEFENCE_MAX_PWR, self.DEFENCE_MAX_PWR),
            integral_limits=(-500.0, 500.0),
            derivative_alpha=0.20,
        )
        return None

    def exit(self, ctx) -> None:
        self.horizontal_pid.reset()
        self.vertical_pid.reset()
        return None

    def update(self, ctx, **data) -> Optional[Transition]:

        def floating(v):
            try:
                return float(v)
            except Exception:
                return 0.0
        if not ctx:
            raise Warning("Global data struct not passed in")

        if 'output_struct' not in ctx:
            raise AttributeError("Cannot find global data struct")

        if 'data_lock' not in ctx:
            raise AttributeError("Cannot find global data lock")

        data_lock = ctx['data_lock']
        data_struct = ctx['output_struct']

        with data_lock:
            self.ball_dist = floating(data_struct.ball_dist)
            self.ball_dir = floating(data_struct.ball_dir)
            self.yellowdir = floating(data_struct.goal_yellow.dir)
            self.bluedir = floating(data_struct.goal_blue.dir)
            self.yellowdist = floating(data_struct.goal_yellow.dist)
            self.bluedist = floating(data_struct.goal_blue.dist)
            self.ball_front = data_struct.ball_front
            self.ball_back = data_struct.ball_back
            self.target_yellow = data_struct.target_yellow
            self.target_blue = data_struct.target_blue
            self.yellowgoal_found = data_struct.goal_yellow.found
            self.bluegoal_found = data_struct.goal_blue.found

            ball_exists = data_struct.ball_exists

        def defencegoaldir():
            if self.target_yellow and self.bluegoal_found:
                return self.bluedir
            if self.target_blue and self.yellowgoal_found:
                return self.yellowdir
            return 0.0

        def defencegoaldist():
            if self.target_yellow and self.bluegoal_found:
                return self.bluedist
            if self.target_blue and self.yellowgoal_found:
                return self.yellowdist
            return 0.0

        def defencegoal_found():
            if self.target_yellow:
                return self.bluegoal_found
            if self.target_blue:
                return self.yellowgoal_found
            return False

        def defensive_target():

            ball_angle = math.radians(self.ball_dir)
            ball_x = self.ball_dist * math.sin(ball_angle)
            ball_y = self.ball_dist * math.cos(ball_angle)
            goal_dir = defencegoaldir()
            goal_dist = defencegoaldist()
            goal_angle = math.radians(goal_dir)
            goal_x = goal_dist * math.sin(goal_angle)
            goal_y = goal_dist * math.cos(goal_angle)
            dx = ball_x - goal_x
            dy = ball_y - goal_y
            length = math.hypot(dx, dy)

            if length < 1e-6: return 0.0, 0.0
            ux = dx / length
            uy = dy / length
            target_x = (goal_x+ ux * self.DEFENCE_DISTANCE_FROM_GOAL)
            target_y = (goal_y+ uy * self.DEFENCE_DISTANCE_FROM_GOAL)
            return target_x, target_y

        self.move_pwr = 0.0
        self.movedir = 0.0
        self.targetyaw = 0.0
        self.pidtarget = 0
        self.defence_target_x = 0.0
        self.defence_target_y = 0.0

        if ball_exists and defencegoal_found():
            self.pidtarget = 1
            (self.defence_target_x, self.defence_target_y) = defensive_target()
            x_error = self.defence_target_x
            y_error = self.defence_target_y

            if abs(x_error) <= self.DEFENCE_POSITION_TOLERANCE:
                x_error = 0.0
                self.horizontal_pid.reset_integral()
            if abs(y_error) <= self.DEFENCE_POSITION_TOLERANCE:
                y_error = 0.0
                self.vertical_pid.reset_integral()

            self.defence_x_output = self.horizontal_pid.update(x_error)
            self.defence_y_output = self.vertical_pid.update(y_error)

            if x_error == 0.0:
                self.defence_x_output = 0.0
            if y_error == 0.0:
                self.defence_y_output = 0.0

            raw_power = math.hypot(self.defence_x_output, self.defence_y_output)

            if raw_power > 1e-6:
                self.movedir = (math.degrees(math.atan2(self.defence_x_output, self.defence_y_output))% 360)
                self.move_pwr = min(raw_power, self.DEFENCE_MAX_PWR)

            else:
                self.movedir = 0.0
                self.move_pwr = 0.0

        elif ball_exists:
            self.horizontal_pid.reset()
            self.vertical_pid.reset()
            self.defence_x_output = 0.0
            self.defence_y_output = 0.0
            self.pidtarget = 1
            self.movedir = 0.0
            self.move_pwr = 0.0

        else:
            self.horizontal_pid.reset()
            self.vertical_pid.reset()
            self.defence_x_output = 0.0
            self.defence_y_output = 0.0
            self.pidtarget = 0
            self.movedir = 0.0
            self.move_pwr = 0.0

        print(
            f"[Movedir: {self.movedir:.1f}]",
            f"[Move pwr: {self.move_pwr:.3f}]",
            f"[Ball dir: {self.ball_dir:.1f}]",
            f"[Ball dist: {self.ball_dist:.1f}]",
            f"[Def goal dir: {defencegoaldir():.1f}]",
            f"[Def goal dist: {defencegoaldist():.1f}]",
            f"[Target X: {self.defence_target_x:.1f}]",
            f"[Target Y: {self.defence_target_y:.1f}]",
            f"[X PID: {self.defence_x_output:.3f}]",
            f"[Y PID: {self.defence_y_output:.3f}]",
            f"[target yellow]" if self.target_yellow else
            f"[target blue]" if self.target_blue else
            f"[not targeting any goal]",
            f"[ball_back]" if self.ball_back else
            f"[ball_front]" if self.ball_front else
            f"[ball not captured]",
        )

        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = True
            data_struct.output.move_dir = float(self.movedir)
            data_struct.output.move_pwr = float(self.move_pwr)
            data_struct.output.x_comp = 0.0
            data_struct.output.y_comp = 0.0
            data_struct.output.PID_target = self.pidtarget
            data_struct.output.desired_colour = 0xFFFFFFFF
            data_struct.output.desired_threshold = -1.0
            data_struct.output.desired_yaw = (float(self.targetyaw) % 360)
            data_struct.output.dribbler_speed = 0.0

    def on_event(self, ctx, event: str, **data) -> Optional[Transition]:
        return None

    def guard(self, ctx, target: type[State], **data) -> bool:
        return True