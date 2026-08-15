import time
import asyncio
import cv2
import numpy as np
import math
from typing import Any
from .geometry import compute_vector
from .utils import get_mask, scan_radial_mask, filter_mask_by_area
from .state import LinePoint
from hal.camera import CameraManager
from hal.comms_uart import UARTChannel, MessageType

class BallTracker:
    def __init__(self, loop=None, robot: dict[str: Any]=None):
        cv2.setUseOptimized(True)
        self.debug = True
        self.tracking = True
        self.stats = True
        self.IMG_SIZE = 1000
        self.circle_threshold = 0.1
        self.fallback_threshold = 10
        self.first_orange_color_bounds = ([0, 180, 100], [8, 255, 255])
        self.second_orange_color_bounds = ([0, 180, 50], [8, 255, 255])
        self.first_blue_color_bounds = ([100, 90, 20], [160, 255, 255])  
        self.second_blue_color_bounds = ([90, 90, 20], [160, 255, 255])  
        self.first_yellow_color_bounds = ([10, 210, 20], [25, 255, 255])  
        self.second_yellow_color_bounds = ([10, 210, 50], [25, 255, 255]) 
        self.white_color_bounds = ([0, 0, 35], [179, 65, 255]) 
        self.mirror_radius = 480
        self.line_angle_bins = 72  
        self.line_radius_bins = 150
        self.line_min_radius = 186
        self.line_max_radius = self.mirror_radius  
        self.line_max_thickness_px = 40   
        self.line_min_component_area = 1200
        self.line_angle_tolerance_bins = 1  
        self.line_radius_tolerance_px = None 

        self._line_theta_raw_rad = [
            bin_idx * 2.0 * math.pi / self.line_angle_bins
            for bin_idx in range(self.line_angle_bins)
        ]
        self._line_angle_table = [
            (bin_idx * 360.0 / self.line_angle_bins + 90.0) % 360.0
            for bin_idx in range(self.line_angle_bins)
        ]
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
            cv2.setNumThreads(2)
        except Exception:
            pass

        self.data_lock = robot['data_lock']
        # Vision output values
        self.balldir= None
        self.truedist = None
        self.x_comp = None
        self.y_comp = None
        self.sees_ball = False
        self.yellowdir = 0
        self.bluedir = 0
        self.yellowdist = None
        self.bluedist = None
        self.line_points = []  
        self.callback_functions = [self.copy_data]

        # FPS
        self.frame_times = []
        self.max_frame_history = 30
        self.last_frame_time = time.time()

    def copy_data(self):
        """
        Pre-defined callback function that MUST be used.
        This function copies the ball processing data (post callback) into the universal data struct.
        It does not take any arguments.
        """ 
        with self.data_lock:
            #Ball_dir Sending
            raw = float(self.balldir) if self.balldir is not None else None
            if raw is None:
                self.data_struct.ball_dir = -1.0
            elif raw > 180:
                self.data_struct.ball_dir = 540.0 - raw
            else:
                self.data_struct.ball_dir = 180.0 - raw

            self.data_struct.ball_dist = float(self.truedist if (self.truedist is not None) else -1)

            #YellowGoal_dir Sending
            raw = float(self.yellowdir) if self.yellowdir is not None else None
            if raw is None:
                self.data_struct.goal_yellow.dir = -1.0
            elif raw > 180:
                self.data_struct.goal_yellow.dir = 540.0 - raw
            else:
                self.data_struct.goal_yellow.dir = 180.0 - raw

            self.data_struct.goal_yellow.dist = float(self.yellowdist) if (self.yellowdist is not None) else -1.0

            self.data_struct.goal_yellow.found = self.yellowdir is not None

            #BlueGoal_dir Sending
            raw = float(self.bluedir) if self.bluedir is not None else None
            if raw is None:
                self.data_struct.goal_blue.dir = -1.0
            elif raw > 180:
                self.data_struct.goal_blue.dir = 540.0 - raw
            else:
                self.data_struct.goal_blue.dir = 180.0 - raw
            
            self.data_struct.goal_blue.dist = float(self.bluedist) if (self.bluedist is not None) else -1.0

            self.data_struct.goal_blue.found = self.bluedir is not None

            self.data_struct.ball_exists = self.sees_ball

            #Line points sending
            remapped_points = []
            for raw_dir, dist_px in self.line_points:
                remapped_dir = 540.0 - raw_dir if raw_dir > 180 else 180.0 - raw_dir
                remapped_points.append(LinePoint(dir=remapped_dir, dist=dist_px))
            self.data_struct.vision_line_points = remapped_points

    def process_frame(self, rgb_array, hsv_array):
        
        current_time = time.time()
        self.frame_times.append(current_time - self.last_frame_time)
        self.last_frame_time = current_time
        if len(self.frame_times) > self.max_frame_history:
            self.frame_times.pop(0)

        #----------- PRE PROCESSING -----------#
        mask_size = (self.IMG_SIZE, self.IMG_SIZE)
        mask_center = (498, 544)
        self.center = mask_center

        cv2.circle(rgb_array, mask_center, radius=60, color=(0, 0, 0), thickness=-1)

        try:   
            new_mirror_mask = np.zeros(rgb_array.shape[:2], dtype=np.uint8)
            cv2.circle(new_mirror_mask, mask_center, self.mirror_radius, 255, -1)
            inverted_mask = new_mirror_mask
            rgb_array[:] = cv2.bitwise_and(rgb_array, rgb_array, mask=inverted_mask)
            hsv_array[:] = cv2.bitwise_and(hsv_array, hsv_array, mask=inverted_mask)
        except Exception as e:
            print('exception in mask')
            print(e)
        ###


        rgb_masked = rgb_array
        hsv_masked = cv2.cvtColor(rgb_masked, cv2.COLOR_BGR2HSV)


        orangemask1 = get_mask(hsv_masked, *self.first_orange_color_bounds)
        orangemask2 = get_mask(hsv_masked, *self.second_orange_color_bounds)
        orangemask = cv2.bitwise_or(orangemask1, orangemask2)

        bluemask1 = get_mask(hsv_masked, *self.first_blue_color_bounds)
        bluemask2 = get_mask(hsv_masked, *self.second_blue_color_bounds)
        bluemask = cv2.bitwise_or(bluemask1, bluemask2)
        bluemask = cv2.morphologyEx(bluemask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

        yellowmask1 = get_mask(hsv_masked, *self.first_yellow_color_bounds)
        yellowmask2 = get_mask(hsv_masked, *self.second_yellow_color_bounds)
        yellowmask = cv2.bitwise_or(yellowmask1, yellowmask2)
        yellowmask = cv2.morphologyEx(yellowmask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

        whitemask = get_mask(hsv_masked, *self.white_color_bounds)
        whitemask = filter_mask_by_area(whitemask, self.line_min_component_area)
        line_found, line_radius_px = scan_radial_mask(
            whitemask, self.center, self.line_max_radius,
            self.line_angle_bins, self.line_radius_bins,
            min_radius=self.line_min_radius,
            max_thickness_px=self.line_max_thickness_px,
            angle_tolerance_bins=self.line_angle_tolerance_bins,
            radius_tolerance_px=self.line_radius_tolerance_px,
        )
        self.line_points = [
            (self._line_angle_table[i], float(line_radius_px[i]))
            for i in range(self.line_angle_bins) if line_found[i]
        ]

        if self.debug:
            for i in range(self.line_angle_bins):
                if not line_found[i]:
                    continue
                r = float(line_radius_px[i])
                theta = self._line_theta_raw_rad[i]
                lx = int(self.center[0] + r * math.cos(theta))
                ly = int(self.center[1] + r * math.sin(theta))
                cv2.circle(rgb_array, (lx, ly), 12, (255, 0, 255), -1)

        orangecontours, _ = cv2.findContours(orangemask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        bluecontours, _ = cv2.findContours(bluemask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        yellowcontours, _ = cv2.findContours(yellowmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        orangecontours = [cnt for cnt in orangecontours if cv2.contourArea(cnt) > 8]
        bluecontours = [cnt for cnt in bluecontours if cv2.contourArea(cnt) > 40]
        yellowcontours = [cnt for cnt in yellowcontours if cv2.contourArea(cnt) > 40]
        if self.tracking:
            cv2.drawContours(rgb_array, orangecontours, -1, (0, 0, 255), 2)
        if self.debug:
            # Draw red outline around all contours
            cv2.drawContours(rgb_array, bluecontours, -1, (0, 0, 255), 2)
            cv2.drawContours(rgb_array, yellowcontours, -1, (0, 0, 255), 2)


        self.sees_ball = False
        self.sees_blue_goal = False
        self.sees_yellow_goal = False
        self.bluedir = None
        self.bluedist = None
        self.yellowdir = None
        self.yellowdist = None
        if bluecontours:
            largest_contour = max(bluecontours, key=cv2.contourArea)
            
            M = cv2.moments(largest_contour)
            if M["m00"] != 0:
                x = int(M["m10"] / M["m00"])
                y = int(M["m01"] / M["m00"])
                
                if self.debug:
                    cross_size = 14
                    cv2.line(rgb_array, (x - cross_size, y), (x + cross_size, y), (0, 255, 0), 2)
                    cv2.line(rgb_array, (x, y - cross_size), (x, y + cross_size), (0, 255, 0), 2)
                    

                    text = f"({x}, {y})"
                    cv2.putText(rgb_array, text, (x + 15, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(rgb_array, "Blue Goal", (x + 15, y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                self.bluedir, self.bluedist, _, _ = compute_vector(self.center, x, y)
                self.sees_blue_goal = True

        if yellowcontours:
            largest_contour = max(yellowcontours, key=cv2.contourArea)
            
            M = cv2.moments(largest_contour)
            if M["m00"] != 0:
                x = int(M["m10"] / M["m00"])
                y = int(M["m01"] / M["m00"])
                
                if self.debug:
                    cross_size = 14
                    cv2.line(rgb_array, (x - cross_size, y), (x + cross_size, y), (0, 255, 0), 2)
                    cv2.line(rgb_array, (x, y - cross_size), (x, y + cross_size), (0, 255, 0), 2)
                    

                    text = f"({x}, {y})"
                    cv2.putText(rgb_array, text, (x + 15, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(rgb_array, "Yellow Goal", (x + 15, y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                self.yellowdir, self.yellowdist, _, _ = compute_vector(self.center, x, y)

                self.sees_yellow_goal = True

        if orangecontours:
            largest_contour = max(orangecontours, key=cv2.contourArea)
            
            M = cv2.moments(largest_contour)
            if M["m00"] != 0:
                x = int(M["m10"] / M["m00"])
                y = int(M["m01"] / M["m00"])
                
                if self.debug:
                    cross_size = 8
                    cv2.line(rgb_array, (x - cross_size, y), (x + cross_size, y), (0, 255, 0), 2)
                    cv2.line(rgb_array, (x, y - cross_size), (x, y + cross_size), (0, 255, 0), 2)
                    

                    text = f"({x}, {y})"
                    cv2.putText(rgb_array, text, (x + 15, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(rgb_array, "Ball", (x + 15, y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                self.balldir, self.truedist, self.x_comp, self.y_comp = compute_vector(self.center, x, y)
                self.sees_ball = True

        if self.stats:
            if self.sees_blue_goal:
                info_text = f"Blue Dir: {self.bluedir:.1f}"
                cv2.putText(rgb_array, info_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            else:
                info_text = f"No Blue Goal"
                cv2.putText(rgb_array, info_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            if self.sees_yellow_goal:
                info_text = f"Yellow Dir: {self.yellowdir:.1f}"
                cv2.putText(rgb_array, info_text, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            else:
                info_text = f"No Yellow Goal"
                cv2.putText(rgb_array, info_text, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
            if self.sees_ball:
                info_text = f"Ball Dir: {self.balldir:.1f}"
                self.sees_ball = True
                cv2.putText(rgb_array, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            
            else:
                info_text = f"No ball"
                self.sees_ball = False
                cv2.putText(rgb_array, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            line_text = f"Line: {len(self.line_points)} pts"
            cv2.putText(rgb_array, line_text, (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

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
