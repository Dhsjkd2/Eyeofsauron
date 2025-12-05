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

        with data_lock:
            ball_dist = data_struct.ball_dist
            ball_dir = data_struct.ball_dir
            """
            yellowdir = data_struct.yellow_goal.dir
            yellowgoal = data_struct.yellow_goal.found
            bluedir = data_struct.blue_goal.dir
            bluegoal = data_struct.blue_goal.found
            """

        #Default
        movedir = -1.0
        xcomp = 0.0
        ycomp = 0.0
        move_pwr = 0.0
        direction = 0.0
        bluedir = -1
        bluegoal = -1
    
        #ALL CODE ASSUMES DIRECTION IS CORRECT
  
        if ball_dir != -1 and ball_dist>0: #If there is some ball direction and distance
            ball_x = ball_dist*math.cos(math.radians(ball_dir)) #Ball coordinates
            ball_y = ball_dist*math.sin(math.radians(ball_dir))


            if -5 < ball_x < 5 and ball_y > 5: #If the ball is in the robot's capture range.
                time.sleep(0.5) #wait

                if bluegoal and bluedir != -1:
                # Aim directly at blue goal
                    direction = bluedir % 360.0
                else:
                # If not, just push in the ball's forward direction
                    direction = ball_dir % 360.0

                #move the ball in the goal direction
                xcomp = math.cos(math.radians(direction))
                ycomp = math.sin(math.radians(direction))
                movedir = float(direction)
                move_pwr=1.0

            #If it's not in the capture range
            else:
                offset_behind = 50.0
                target_x=ball_x
                target_y=ball_y-offset_behind #sets the target position.
                target_dist=math.hypot(target_x, target_y)

                if target_dist > 1e-3: #avoid jitter
                    direction = math.degrees(math.atan2(target_y, target_x)) % 360.0
                    xcomp = math.cos(math.radians(direction)) #move an x-component of target
                    ycomp = math.sin(math.radians(direction)) #move a y-component of target
                    movedir=float(direction)

                    if target_dist < 50.0: #speeds at different distances
                        move_pwr = 0.4
                    elif target_dist < 100.0:
                        move_pwr = 0.8
                    else:
                        move_pwr = 1.0
                else: #just don't move
                    movedir = -1.0
                    xcomp = 0.0
                    ycomp = 0.0
                    move_pwr = 0.0
        else:
            #invalid ball direction and ball distance
            movedir = -1.0
            xcomp = 0.0
            ycomp = 0.0
            move_pwr = 0.0

        print("direction:", round(direction, 2),"ball_dir:", round(ball_dir, 2),"ball_dist:", round(ball_dist, 2),"move_pwr:", round(move_pwr, 2))

        """Relative Velocity Logic
         
        movedir = -1.0
        xcomp = 0.0
        ycomp = 0.0
        move_pwr = 0.0
        direction = 0.0

        #Target Vector      
        def Compute_Targetvector (x,y,bx,by,vx,vy,vbx,vby):
            V_RrelF = (vx, vy)
            V_TPrelR = (vbx, vby)
            a = 0.4  # weighted constant
            R_pos = (x, y)
            B_pos = (bx, by)

            def D_unitv():
                dx = R_pos[0] - B_pos[0]
                dy = R_pos[1] - B_pos[1]
                mag = math.hypot(dx, dy)

                if mag == 0:
                    return (0.0, 0.0)

                return (dx / mag, dy / mag)

            D_vec = D_unitv()
            D_scaledv = (a*D_vec[0], a*D_vec[1])
            V_target = (V_RrelF[0] + V_TPrelR[0] + D_scaledv[0],V_RrelF[1] + V_TPrelR[1] + D_scaledv[1])

            return V_target
        
        V_target = Compute_Targetvector (x,y,bx,by,vx,vy,vbx,vby)
        speed = math.hypot(V_target[0],V_target[1])
        ball_dir=math.degrees(math.atan2(by,bx)) %360
        ball_dist=math.hypot(bx,by)
        #ALL CODE ASSUMES DIRECTION IS CORRECT
  
        if ball_dir != -1 and ball_dist>0: #If there is some ball direction and distance
            if -5 < bx < 5 and by > 5: #If the ball is in the robot's capture range.
                time.sleep(0.5) #wait
                if bluegoal and bluedir != -1:
                # Aim directly at blue goal
                    direction = bluedir % 360.0
                else:
                # If not, just push in the ball's forward direction
                    direction = ball_dir % 360.0
                #move the ball in the goal direction
                xcomp = math.cos(math.radians(direction))
                ycomp = math.sin(math.radians(direction))
                movedir = float(direction)
                move_pwr=1.0
            #If it's not in the capture range
            else:
                V_max = 500

                if 0 < speed:
                    xcomp = V_target[0]/speed
                    ycomp = V_target[1]/speed
                    move_pwr=min(speed/ V_max, 1.0)
            
                else:
                    xcomp = 0.0
                    ycomp = 0.0
                    move_pwr = 0.0
                    movedir = -1.0
        
            movedir=math.atan(V_target[0], V_target[1])

        else:
            #invalid ball direction and ball distance
            movedir = -1.0
            xcomp = 0.0
            ycomp = 0.0
            move_pwr = 0.0

        print("V_target:", round(V_target, 2),"ball_dir:", round(ball_dir, 2),"ball_dist:", round(ball_dist, 2),"move_pwr:", round(move_pwr, 2))"""

        with data_lock:
            data_struct.output = cam_data.UndercarriageCMD()
            data_struct.output.running = False
            data_struct.output.move_dir = movedir
            data_struct.output.move_pwr = move_pwr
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