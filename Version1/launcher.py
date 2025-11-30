<<<<<<< HEAD
import gc
import asyncio
import threading
import time
import sys, pathlib
import logging
from dataclasses import dataclass
from threading import Lock
# compatability trick
if __package__ is None or __package__ == "":
    sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))
    __package__ = "Version1"

UNDERCARRIAGE_PORT = '/dev/ttyUSB0'

robot_components = {}
robot_controllers = {}
robot_vision_system = {}

logging = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, filename='robot_log.txt', filemode='a',)

''' Initialise data structure '''
try:
    from components.state import DataStruct
    robot_components['output_struct'] = DataStruct()
    robot_components['data_lock'] = Lock()
except Exception as e:
    logging.error(f"Failed to initialise data structure. Error: {e}")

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
    logging.error(f"Failed to initialise camera. Error: {e}")

''' Initialise comms '''
try:
    from hal.comms_uart import UARTChannel
    tries = 5
    while (tries != 0):
        try:
            robot_components['data_channel'] = UARTChannel(baud=115200, commport=UNDERCARRIAGE_PORT, robot=robot_components)
            break
        except:
            tries = tries - 1
            time.sleep(1)
except Exception as e:
    logging.error(f"Failed to initialise UART channel. Error: {e}")

''' Initialise'''
try:
    from components.buttons import Buttons
    robot_components['buttons'] = Buttons()
except Exception as e:
    logging.error(f"Failed to initialise buttons. Error: {e}")

''' Initialise FSM '''
try:
    from components.statedefs import *
    from components.statemachine import *
    robot_controllers['state_machine'] = StateMachine(initial = Testing, robot=robot_components)
except Exception as e:
    logging.error(f"Failed to initialise FSM. Error: {e}")

''' Initialise ball tracker '''
try:
    from components.tracker import BallTracker
    robot_vision_system['omni_cam'] = BallTracker(robot=robot_components)
except Exception as e:
    logging.error(f"Failed to initialise BallTracker. Error: {e}")

async def main():
    try:
        all_tasks = []
        '''Setup all background tasks (streaming, etc.)'''
        '''[UART RX + TX task][Camera streaming / start task][TX helper]'''
        background_tasks = []
        for component in robot_components.values():
            if hasattr(component, 'tasks'):
                for task in component.tasks:
                    background_tasks.append(asyncio.create_task(task()))
        all_tasks.extend(background_tasks)
        '''Setup higher-level tasks'''
        highlevel_tasks = []
        for controller in robot_controllers.values():
            if hasattr(controller, 'tasks'):
                for task in controller.tasks:
                    highlevel_tasks.append(asyncio.create_task(task()))
        all_tasks.extend(highlevel_tasks)
        '''Setup vision system tasks'''
        computer_vision_tasks = []
        for cam in robot_vision_system.values():
            if hasattr(cam, 'tasks'):
                for task in cam.tasks:
                    computer_vision_tasks.append(asyncio.create_task(task()))
        all_tasks.extend(computer_vision_tasks)

        """
        Input data format:
        {
            "msg": camera_data_protobuf
            "ball_dir": float
            "ball_dist": float
        }
        """
        await asyncio.gather(*all_tasks)
    except KeyboardInterrupt:
        # first send stop packet
        for task in all_tasks:
            task.cancel()

if __name__ == '__main__':
    asyncio.run(main())
=======
import gc
import asyncio
import threading
import time
import sys, pathlib
from dataclasses import dataclass
from threading import Lock
# compatability trick
if __package__ is None or __package__ == "":
    sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))
    __package__ = "Version1"

UNDERCARRIAGE_PORT = '/dev/ttyUSB0'

robot_components = {}
robot_controllers = {}
robot_vision_system = {}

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
    tries = 5
    while (tries != 0):
        try:
            robot_components['data_channel'] = UARTChannel(baud=115200, commport=UNDERCARRIAGE_PORT, robot=robot_components)
            break
        except:
            tries = tries - 1
            time.sleep(1)
except Exception as e:
    print(f"Failed to initialise UART channel. Error: {e}")

''' Initialise'''
try:
    from components.buttons import Buttons
    robot_components['buttons'] = Buttons()
except Exception as e:
    print(f"Failed to initialise buttons. Error: {e}")

''' Initialise FSM '''
try:
    from components.statedefs import *
    from components.statemachine import *
    robot_controllers['state_machine'] = StateMachine(initial = Testing, robot=robot_components)
except Exception as e:
    print(f"Failed to initialise FSM. Error: {e}")

''' Initialise ball tracker '''
try:
    from components.tracker import BallTracker
    robot_vision_system['omni_cam'] = BallTracker(robot=robot_components)
except Exception as e:
    print(f"Failed to initialise BallTracker. Error: {e}")

async def main():
    try:
        all_tasks = []
        '''Setup all background tasks (streaming, etc.)'''
        '''[UART RX + TX task][Camera streaming / start task][TX helper]'''
        background_tasks = []
        for component in robot_components.values():
            if hasattr(component, 'tasks'):
                for task in component.tasks:
                    background_tasks.append(asyncio.create_task(task()))
        all_tasks.extend(background_tasks)
        '''Setup higher-level tasks'''
        highlevel_tasks = []
        for controller in robot_controllers.values():
            if hasattr(controller, 'tasks'):
                for task in controller.tasks:
                    highlevel_tasks.append(asyncio.create_task(task()))
        all_tasks.extend(highlevel_tasks)
        '''Setup vision system tasks'''
        computer_vision_tasks = []
        for cam in robot_vision_system.values():
            if hasattr(cam, 'tasks'):
                for task in cam.tasks:
                    computer_vision_tasks.append(asyncio.create_task(task()))
        all_tasks.extend(computer_vision_tasks)

        """
        Input data format:
        {
            "msg": camera_data_protobuf
            "ball_dir": float
            "ball_dist": float
        }
        """
        await asyncio.gather(*all_tasks)
    except KeyboardInterrupt:
        # first send stop packet
        for task in all_tasks:
            task.cancel()

if __name__ == '__main__':
    asyncio.run(main())
>>>>>>> 4bb3f56cb30ea432ca1cb0189e65c506a1c89794
