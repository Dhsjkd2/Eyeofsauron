import gc
import asyncio
import threading
import time
from dataclasses import dataclass
from threading import Lock
from components.state import DataStruct


UNDERCARRIAGE_PORT = '/dev/ttyUSB0'

robot_components = {}

''' Initialise data structure '''
try:
    from components.state import DataStruct
    robot_components['output_struct'] = DataStruct()
    robot_components['data_lock'] = Lock()
except Exception as e:
    print(f"Failed to initialise data structure. Error: {e}")

''' Initialise camera '''
try:
    from hal.camera import CameraManager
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
    from hal.comms_uart import UARTChannel
    robot_components['data_channel'] = UARTChannel(commport=UNDERCARRIAGE_PORT)
except Exception as e:
    print(f"Failed to initialise UART channel. Error: {e}")

''' Initialise FSM '''
try:
    from components.statemachine import StateMachine
    from components.statedefs import *
    robot_components['fsm'] = StateMachine()
except Exception as e:
    print(f"Failed to initialise FSM. Error: {e}")

async def main():
    try:
        '''Setup all background tasks (streaming, etc.)'''
        '''[UART RX + TX task][Camera streaming / start task][TX helper]'''
        background_tasks = []
        for component in robot_components.values():
            if hasattr(component, 'tasks'):
                for task in component.tasks:
                    background_tasks.append(task)
        await asyncio.gather(*background_tasks)

        '''Setup global data structs + FSM + ball tracker'''

    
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
            ...
    except KeyboardInterrupt:
        # first send stop packet
        for task in background_tasks:
            task.cancel()

if __name__ == '__main__':
    asyncio.run(main)
