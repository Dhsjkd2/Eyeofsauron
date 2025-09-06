import time
import threading
import asyncio
import cv2
import numpy as np
import math
from typing import Any
from .geometry import compute_vector
from .utils import get_mask, filter_contours
from hal.camera import CameraManager
from hal.comms_uart import UARTChannel, MessageType

class BallTracker:
    def __init__(self, loop=None, robot: dict[str: Any]=None):
        cv2.setUseOptimized(True)
        self.IMG_SIZE = 1000
        self.circle_threshold = 0.1
        self.fallback_threshold = 10
        self.first_orange_color_bounds = ([170, 120, 100], [180, 255, 255])
        self.second_orange_color_bounds = ([0, 120, 100], [20, 255, 255])
        self.blue_color_bounds = ([255, 0, 0], [240, 20, 0])
        if 'camera' not in robot:
            raise AttributeError("Camera not found in robot")
        if 'output_struct' not in robot:
            raise AttributeError("Output data structure not found in robot")
        if 'data_lock' not in robot:
            raise AttributeError("Did not initialise / pass in a data lock for the main robot struct")
        self.camera = robot['camera']
        self.data_struct = robot['output_struct']
        self.camera.set_cam_callback(self.process_frame)
        self.center = self.camera.center
        try:
            cv2.setNumThreads(2)  # small frames: fewer threads often wins
        except Exception:
            pass
        self.lock = threading.Lock()  # For thread-safe data access
        self.data_lock = robot['data_lock']
        # Vision output values
        self.balldir= None
        self.truedist = None
        self.x_comp = None
        self.y_comp = None
        self.sees_ball = False
        self.callback_functions = [self.copy_data]

        # FPS
        self.frame_times = []
        self.max_frame_history = 30
        self.last_frame_time = time.time()

        
    def shift_mask(self, mask, dx, dy):
        rows, cols = mask.shape[:2]
        translation_matrix = np.float32([[1, 0, dx], [0, 1, dy]])
        shifted_mask = cv2.warpAffine(mask, translation_matrix, (cols, rows), borderValue=0)
        return shifted_mask

    def copy_data(self):
        """
        Pre-defined callback function that MUST be used.
        This function copies the ball processing data (post callback) into the universal data struct.
        It does not take any arguments.
        """ 
        with self.data_lock:
            # use -1 to indicate not found as it is wildly impossible (0 degrees is forwards)
            # added a 90 degree offset for the motor maths, because 0 degrees is to the +x direction
            self.data_struct.ball_dir = float(self.balldir + 90 if (self.balldir is not None) else -1)
            self.data_struct.ball_dist = float(self.truedist if (self.truedist is not None) else -1)
            

    def process_frame(self, rgb_array, hsv_array):
        
        current_time = time.time()
        self.frame_times.append(current_time - self.last_frame_time)
        self.last_frame_time = current_time
        if len(self.frame_times) > self.max_frame_history:
            self.frame_times.pop(0)

        #----------- PRE PROCESSING -----------#
        mask_size = (self.IMG_SIZE, self.IMG_SIZE)
        
        # cv2.circle(rgb_array, (480, 520), 50, 0, 255, -1)
        # mask_center = (mask_size[0] // 2, mask_size[1] // 2)
        mask_center = (480, 550)
        self.center = mask_center

        # mirror_mask = np.zeros(mask_size, dtype=np.uint8)
        # cv2.circle(mirror_mask, mask_center, mask_size[0] // 3, 255, -1)

        # hole_mask = np.ones(mask_size, dtype=np.uint8) * 255
        # cv2.circle(hole_mask, mask_center, 30, 0, -1)

        cv2.circle(rgb_array, mask_center, 40, 0, 255, -1)
        cv2.circle(hsv_array, mask_center, 40, 0, 255, -1)



        # new_mirror_mask = np.zeros(mask_size, dtype=np.uint8)
        # cv2.circle(new_mirror_mask, mask_center, 200, 255, -1)
        
        # rgb_array = cv2.bitwise_and(rgb_array, rgb_array, mask=new_mirror_mask)
        # hsv_array = cv2.bitwise_and(hsv_array, hsv_array, mask=new_mirror_mask)

        ###        
        try:
                
            new_mirror_mask = np.zeros(rgb_array.shape[:2], dtype=np.uint8)
            cv2.circle(new_mirror_mask, mask_center, 480, 255, -1)
            # inverted_mask = cv2.bitwise_not(new_mirror_mask)
            inverted_mask = new_mirror_mask
            rgb_array[:] = cv2.bitwise_and(rgb_array, rgb_array, mask=inverted_mask)
            hsv_array[:] = cv2.bitwise_and(hsv_array, hsv_array, mask=inverted_mask)
        except Exception as e:
            print('exception in mask')
            print(e)
        ###


        rgb_masked = rgb_array
        rgb_masked = rgb_masked
        hsv_masked = cv2.cvtColor(rgb_masked, cv2.COLOR_BGR2HSV)


        orangemask1 = get_mask(hsv_masked, *self.first_orange_color_bounds)
        orangemask2 = get_mask(hsv_masked, *self.second_orange_color_bounds)
        orangemask = cv2.bitwise_or(orangemask1, orangemask2)
        # kernel = np.ones((2, 2), np.uint8)
        # orangemask = cv2.morphologyEx(orangemask, cv2.MORPH_OPEN, kernel)
        # orangemask = cv2.morphologyEx(orangemask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(orangemask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        contours = [cnt for cnt in contours if cv2.contourArea(cnt) > 8]

        # Draw red outline around all contours
        cv2.drawContours(rgb_array, contours, -1, (0, 0, 255), 2)

        self.sees_ball = False
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            
            M = cv2.moments(largest_contour)
            if M["m00"] != 0:
                x = int(M["m10"] / M["m00"])
                y = int(M["m01"] / M["m00"])
                

                cross_size = 14
                cv2.line(rgb_array, (x - cross_size, y), (x + cross_size, y), (0, 255, 0), 2)
                cv2.line(rgb_array, (x, y - cross_size), (x, y + cross_size), (0, 255, 0), 2)


                text = f"({x}, {y})"
                cv2.putText(rgb_array, text, (x + 15, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)


                self.balldir, self.truedist, self.x_comp, self.y_comp = compute_vector(self.center, x, y)
                self.sees_ball = True


        if self.sees_ball:
            info_text = f"Dir: {self.balldir:.1f}"
            cv2.putText(rgb_array, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            comp_text = f"X: {self.x_comp:.2f}, Y: {self.y_comp:.2f}"
            cv2.putText(rgb_array, comp_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        else:
            info_text = f"No ball"
            cv2.putText(rgb_array, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)


        if self.frame_times:
            fps = 1.0 / (sum(self.frame_times) / len(self.frame_times))
            fps_text = f"FPS: {fps:.1f}"
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.7
            thickness = 2
            (text_width, text_height), _ = cv2.getTextSize(fps_text, font, font_scale, thickness)
            text_x = rgb_array.shape[1] - text_width - 10
            text_y = text_height + 10
            cv2.putText(rgb_array, fps_text, (text_x, text_y), font, font_scale, (0, 0, 255), thickness)

        for callback in self.callback_functions:
            try:
                # call any user defined callback functions
                # by default only the callback is the copy function
                callback()
            except Exception as e:
                print(f"Error in callback function. Error: {e}")
                import traceback
                traceback.print_exc()
    
    def add_callback(self, callback) -> bool:
        """
        Adds a callback function to be called after each frame. Note, doesn't take args.

        Args:
        - Callback: the callback function

        Returns:
        - Boolean: True (on success), False (on fail)
        """
        if (len(self.callback_functions) <= 10):
            # only allow a maximum of 10 functions
            self.callback_functions.append(callback)
            return True
        return False

    def remove_callback(self, index: int) -> bool:
        """
        Pops (removes) the callback function at the given index. 

        Args:
        - Index: the index of the callback function to be removed in the list

        Returns:
        - Boolean: True (on success), False (out of range)
        """
        ...
