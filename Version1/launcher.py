import asyncio
import threading
import time
from dataclasses import dataclass

from lib.comms_uart import UARTChannel, MessageType
from lib.tracker import BallTracker


import cv2


UNDERCARRIAGE_PORT = '/dev/ttyUSB0'

async def main():
    setup_trial = 5
    current_commport = None
    ball_tracker = None
    # try setting the code up 5 times
    # if fail, panic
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
    ball_tracker.start_detect()
    # start UART transmit thread
    camera_task = asyncio.create_task(current_commport.camera_task())

    while True:
        # logic here
    
        balldir, truedist, x_c, y_c = ball_tracker.getballdata()
        # grab whatever data from the ball tracker
        #print(balldir, x_c, y_c)
        # process this, decide move direction and calculate whatever blah blah
        # END -> set comms data
        await current_commport.set_comms_data(
            msg_type = MessageType.UNDERCARRIAGE_CMD,
            move_dir = balldir,
            move_pwr = 1,
            x_comp = x_c,
            y_comp = y_c,
            control = False,
            running = True
        )


if __name__ == '__main__':
    asyncio.run(main())