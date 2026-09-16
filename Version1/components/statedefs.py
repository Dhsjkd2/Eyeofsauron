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

__all__ = ["Orbit_AggressiveAttack", "Defence","DirectCapture_AggressiveAttack", "Adaptive_AggressiveAttack"]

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

class Defence(State):
    DEFENCE_DISTANCE_FROM_GOAL=300.0
    DEFENCE_POSITION_TOLERANCE=20.0
    DEFENCE_MAX_PWR=0.80
    MIN_DEFENCE_PWR=0.20

    DEFENCE_KP_Y,DEFENCE_KI_Y,DEFENCE_KD_Y=0.0015,0.0,0.0
    ORBIT_DIST_CONST=400.0
    ORBIT_MAG_CONST=1.6

    def enter(self,ctx,**data):
        self.ball_dir=self.ball_dist=0.0
        self.target_yellow=self.target_blue=False
        self.bluedir=self.yellowdir=self.bluedist=self.yellowdist=0.0
        self.ball_front=self.ball_back=self.bluegoal_found=self.yellowgoal_found=False
        self.pidtarget=0
        self.move_pwr=self.movedir=0.0
        self.defence_target_x=self.defence_target_y=0.0
        self.defence_x_output=self.defence_y_output=0.0
        self.vertical_pid=PID(kp=self.DEFENCE_KP_Y,ki=self.DEFENCE_KI_Y,kd=self.DEFENCE_KD_Y,output_limits=(-self.DEFENCE_MAX_PWR,self.DEFENCE_MAX_PWR),integral_limits=(-500.0,500.0),derivative_alpha=0.20)

    def exit(self,ctx):
        self.vertical_pid.reset()

    def update(self,ctx,**data):
        def floating(v):
            try:return float(v)
            except:return 0.0

        if not ctx:raise Warning("Global data struct not passed in")
        if 'output_struct' not in ctx:raise AttributeError("Cannot find global data struct")
        if 'data_lock' not in ctx:raise AttributeError("Cannot find global data lock")

        data_lock,data_struct=ctx['data_lock'],ctx['output_struct']

        with data_lock:
            self.ball_dist,self.ball_dir=floating(data_struct.ball_dist),floating(data_struct.ball_dir)
            self.yellowdir,self.bluedir=floating(data_struct.goal_yellow.dir),floating(data_struct.goal_blue.dir)
            self.yellowdist,self.bluedist=floating(data_struct.goal_yellow.dist),floating(data_struct.goal_blue.dist)
            self.ball_front,self.ball_back=data_struct.ball_front,data_struct.ball_back
            self.target_yellow,self.target_blue=data_struct.target_yellow,data_struct.target_blue
            self.yellowgoal_found,self.bluegoal_found=data_struct.goal_yellow.found,data_struct.goal_blue.found
            ball_exists=data_struct.ball_exists

        def defencegoaldir():
            if self.target_yellow and self.bluegoal_found:return self.bluedir
            if self.target_blue and self.yellowgoal_found:return self.yellowdir
            return 0.0

        def defencegoaldist():
            if self.target_yellow and self.bluegoal_found:return self.bluedist
            if self.target_blue and self.yellowgoal_found:return self.yellowdist
            return 0.0

        def defencegoal_found():
            if self.target_yellow:return self.bluegoal_found
            if self.target_blue:return self.yellowgoal_found
            return False

        def defencegoal():
            if self.target_yellow:return "Target Blue"
            if self.target_blue:return "Target Yellow"
            return "None"

        def defensive_target():
            ba,ga=math.radians(self.ball_dir),math.radians(defencegoaldir())
            bx,by=self.ball_dist*math.sin(ba),self.ball_dist*math.cos(ba)
            gd=defencegoaldist()
            gx,gy=gd*math.sin(ga),gd*math.cos(ga)
            dx,dy=bx-gx,by-gy
            length=math.hypot(dx,dy)
            if length<1e-6:return 0.0,0.0
            return gx+dx/length*self.DEFENCE_DISTANCE_FROM_GOAL,gy+dy/length*self.DEFENCE_DISTANCE_FROM_GOAL

        def orbit_x(x,y):
            dist=min(math.hypot(x,y),self.ORBIT_DIST_CONST)
            angle=math.degrees(math.atan2(x,y))
            if angle>180:angle-=360
            mag=self.ORBIT_MAG_CONST+(self.ORBIT_DIST_CONST-dist)/self.ORBIT_DIST_CONST
            orbit_angle=max(-90.0,min(90.0,angle*mag))
            return math.sin(math.radians(orbit_angle))*self.DEFENCE_MAX_PWR

        self.move_pwr=self.movedir=0.0
        self.pidtarget=1 if ball_exists else 0
        self.defence_target_x=self.defence_target_y=0.0
        self.defence_x_output=self.defence_y_output=0.0

        if ball_exists and defencegoal_found():
            self.defence_target_x,self.defence_target_y=defensive_target()
            x_error,y_error=self.defence_target_x,self.defence_target_y

            if abs(x_error)<=self.DEFENCE_POSITION_TOLERANCE:x_error=0.0

            if abs(y_error)<=self.DEFENCE_POSITION_TOLERANCE:
                y_error=0.0
                self.vertical_pid.reset_integral()

            self.defence_x_output=orbit_x(x_error,y_error) if x_error else 0.0
            self.defence_y_output=self.vertical_pid.update(y_error) if y_error else 0.0
            raw_power=math.hypot(self.defence_x_output,self.defence_y_output)

            if raw_power>1e-6:
                self.movedir=math.degrees(math.atan2(self.defence_x_output,self.defence_y_output))%360
                self.move_pwr=min(max(raw_power,self.MIN_DEFENCE_PWR),self.DEFENCE_MAX_PWR)

        else:
            self.vertical_pid.reset()

        print(
            f"[Defence Goal:{defencegoal()}] "
            f"[Target:{self.defence_target_x:.0f},{self.defence_target_y:.0f}] "
            f"[OrbitX:{self.defence_x_output:.2f}] "
            f"[YPID:{self.defence_y_output:.2f}] "
            f"[Dir:{self.movedir:.0f}] "
            f"[Pwr:{self.move_pwr:.2f}]"
        )

        with data_lock:
            data_struct.output=cam_data.UndercarriageCMD()
            data_struct.output.running=True
            data_struct.output.move_dir=float(self.movedir)
            data_struct.output.move_pwr=float(self.move_pwr)
            data_struct.output.x_comp=data_struct.output.y_comp=0.0
            data_struct.output.PID_target=self.pidtarget
            data_struct.output.desired_colour=0xFFFFFFFF
            data_struct.output.desired_threshold=-1.0
            data_struct.output.desired_yaw=0.0
            data_struct.output.dribbler_speed=0.0

    def on_event(self,ctx,event:str,**data):return None
    def guard(self,ctx,target:type[State],**data):return True
