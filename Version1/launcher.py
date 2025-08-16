import asyncio
import threading
import time
from dataclasses import dataclass

from comms_uart import UARTChannel, MessageType
from statemachine import RobotStateMachine
from camera import CameraManager
from tracker import BallTracker
from geometry import compute_vector
from utils import get_mask, filter_contours


import cv2


UNDERCARRIAGE_PORT = '/dev/ttyUSB0'

if __name__ == '__main__':
    # setup
    setup_trial = 5
    current_commport = None
    ball_tracker = None
    while(setup_trial > 0):
        try:
            current_commport = UARTChannel(baud=115200, commport=UNDERCARRIAGE_PORT)
            ball_tracker = BallTracker()
            break
        except Exception as e:
            print(f"Error: {e}. Tries left: {setup_trial}")
            setup_trial = setup_trial - 1
            time.sleep(1)
            
            continue
        
    if(not current_commport or not ball_tracker):
        raise RuntimeError("Cannot open camera or tty port...")
    
    # start UART transmit thread

    while True:
        # logic here
       
        balldir, truedist, x_c, y_c = ball_tracker.getballdata()
        # grab whatever data from the ball tracker
        #print(balldir, x_c, y_c)
        # process this, decide move direction and calculate whatever blah blah
        # END -> set comms data
        asyncio.run(current_commport.set_comms_data(
            msg_type = MessageType.UNDERCARRIAGE_CMD,
            move_dir = balldir,
            move_pwr = 1,
            x_comp = x_c,
            y_comp = y_c,
            control = False,
            running = True
        ))
