import gc
import asyncio
import threading
import time
from dataclasses import dataclass
from lib.state import DataStruct
from lib.statemachine import StateMachine
from lib.statedefs import *
from lib.tracker import BallTracker
from lib.comms_uart import MessageType



import cv2

UNDERCARRIAGE_PORT = '/dev/ttyUSB0'

robot_components = {}

''' Initialise camera '''
try:
    from lib.camera import CameraManager
    tries = 5
    while (tries != 0):
        try:
            robot_components['camera'] = CameraManager(1000)
            break
        except:
            tries = tries - 1
            time.sleep(1)
except Exception as e:
    print(f"Failed to initialise camera. Error: {e}")

''' Initialise comms '''
try:
    from lib.comms_uart import UARTChannel
    robot_components['data_channel'] = UARTChannel(commport=UNDERCARRIAGE_PORT)
except Exception as e:
    print(f"Failed to initialise UART channel. Error: {e}")


async def main():
    try:
        '''Setup all background tasks (streaming, etc.)'''
        background_tasks = []
        for component in robot_components.values():
            if hasattr(component, 'tasks'):
                for task in component.tasks:
                    background_tasks.append(task)
        await asyncio.gather(*background_tasks)

        '''Setup global data structs + FSM + ball tracker'''
        current_robot_data = DataStruct()
        fsm = StateMachine(initial=NeutralState, output_struct=current_robot_data)
        tracker = BallTracker(robot=robot_components)
    
        '''Main logic'''
        
        """
        Input data format:
        {
            "msg": camera_data_protobuf
            "ball_dir": float
            "ball_dist": float
        }
        """

        while True:
            # decode buttons
            
            # update ball data
            ball_direction, ball_distance, x_c, y_c = tracker.getballdata()
            state_data = {"msg" : robot_components['data_channel'].get_data(), "ball_dir": ball_direction, "ball_dist": ball_distance}
            # update FSM
            fsm.update(data=state_data)    
            # send updated data to ESP32
            robot_components['data_channel'].set_comms_data(msg_type=MessageType.UNDERCARRIAGE_CMD, desired_colour=b'\xFF\xFF\xFF\xFF', move_dir=current_robot_data.move_direction, move_pwr=current_robot_data.move_power, x_comp=current_robot_data.move_x_c, y_comp = current_robot_data.move_y_c, control=True, running=True, desired_threshold=-1.0)
    except KeyboardInterrupt:
        # graceful shutdown
        ...

if __name__ == '__main__':
    asyncio.run(main)
