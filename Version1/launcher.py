import asyncio
import threading
import time
from dataclasses import dataclass

from lib.comms_uart import UARTChannel, MessageType
from lib.tracker import BallTracker
from lib.statemachine import StateMachine
from lib.statedefs import NeutralState


import cv2


UNDERCARRIAGE_PORT = '/dev/ttyUSB0'

robot_state = {'run': True}

def user_input_handler():
    while True:
        try:
            if input().lower() == 's':
                robot_state['run'] = not robot_state['run']
                status = "running" if robot_state['run'] else "stopped"
                print(f"Robot toggled to {status}")
        except (KeyboardInterrupt, EOFError):
            robot_state['run'] = False
            break


async def main():
    """ ---- SETUP ---- """
    global robot_state

    setup_trial = 5
    current_commport = None
    ball_tracker = BallTracker()
    await ball_tracker.start_detect()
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
    
    input_thread = threading.Thread(target=user_input_handler, daemon=True)
    input_thread.start()
    
    # start UART transmit thread
    ball_tracker_task = asyncio.create_task(ball_tracker.start_detect())
    camera_task = asyncio.create_task(current_commport.camera_task())
    uart_task = asyncio.create_task(current_commport.uart_comms_write())

    # create FSM and check whether to start in attack or defense mode
    
    
    """ ---- MAIN LOOP ----"""
    while True:
        # logic here
    
        balldir, truedist, x_c, y_c = ball_tracker.getballdata()
        # grab whatever data from the ball tracker
        
        if balldir is None:
            balldir = 0

        if x_c is None:
            x_c = 0

        if y_c is None:
            y_c = 0
        print(balldir, x_c, y_c)
        # process this, decide move direction and calculate whatever blah blah
        # END -> set comms data
        
        await current_commport.set_comms_data(
            msg_type = MessageType.UNDERCARRIAGE_CMD,
            move_dir = balldir,
            move_pwr = 1,
            x_comp = x_c,
            y_comp = y_c,
            control = True,
            running = robot_state['run']
        )
        print("sending")
        await asyncio.sleep(0.01)

if __name__ == '__main__':
    asyncio.run(main())
