import time
import threading
import asyncio
import cv2
import numpy as np
import math
from camera import CameraManager
from geometry import compute_vector
from utils import get_mask, filter_contours
from comms_uart import UARTChannel, MessageType

class   BallTracker:
    def __init__(self, uart_instance=None, loop=None):
        cv2.setUseOptimized(True)
        self.IMG_SIZE = 1000
        self.circle_threshold = 0.1
        self.fallback_threshold = 10
        self.orange_color_bounds = ([255, 100, 100], [10, 255, 255])
        self.blue_color_bounds = ([255, 0, 0], [240, 20, 0])
        self.camera = CameraManager(self.IMG_SIZE)
        self.camera.set_cam_callback(self.process_frame)
        self.center = self.camera.center


        self.lock = threading.Lock()  # For thread-safe data access
        # Vision output values
        self.balldir= None
        self.truedist = None
        self.x_comp = None
        self.y_comp = None
        self.sees_ball = False

    def start_detect(self):
        asyncio.run(self.camera.start())
        
    def shift_mask(self, mask, dx, dy):
        rows, cols = mask.shape[:2]
        translation_matrix = np.float32([[1, 0, dx], [0, 1, dy]])
        shifted_mask = cv2.warpAffine(mask, translation_matrix, (cols, rows), borderValue=0)
        return shifted_mask


    def process_frame(self, rgb_array, hsv_array):
        
        #----------- PRE PROCESSING -----------#
        mask_size = (self.IMG_SIZE, self.IMG_SIZE)
        cv2.circle(rgb_array, (480, 540), 40, 0, 255, -1)
        mask_center = (mask_size[0] // 2, mask_size[1] // 2)

        mirror_mask = np.zeros(mask_size, dtype=np.uint8)
        cv2.circle(mirror_mask, mask_center, mask_size[0] // 3, 255, -1)

        hole_mask = np.ones(mask_size, dtype=np.uint8) * 255
        cv2.circle(hole_mask, mask_center, 30, 0, -1)

        rgb_masked = cv2.bitwise_and(rgb_array, rgb_array, mask=mirror_mask)
        rgb_masked = cv2.bitwise_and(rgb_masked, rgb_masked, mask=hole_mask)
        hsv_masked = cv2.cvtColor(rgb_masked, cv2.COLOR_BGR2HSV)

        # Primary orange mask
        orangemask = get_mask(hsv_masked, *self.orange_color_bounds)
        kernel = np.ones((2, 2), np.uint8)
        orangemask = cv2.morphologyEx(orangemask, cv2.MORPH_OPEN, kernel)
        orangemask = cv2.morphologyEx(orangemask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(orangemask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        fallback_triggered = True

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 100:
                continue

            perimeter = cv2.arcLength(contour, True)
            if perimeter == 0:
                continue

            circularity = 4 * math.pi * (area / (perimeter * perimeter))
            if circularity < self.circle_threshold:
                continue

            ((x, y), radius) = cv2.minEnclosingCircle(contour)
            if radius < self.fallback_threshold:
                continue

            # Draw circle and info
            center = (int(x), int(y))
            cv2.circle(rgb_array, center, int(radius), (0, 255, 0), 2)
            text = f"({int(x)}, {int(y)})"
            cv2.putText(rgb_array, text, (int(x) + 10, int(y) - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            # Save computed vector

            self.balldir, self.truedist, self.x_comp, self.y_comp = compute_vector(self.center, x, y)
            self.sees_ball = True

            fallback_triggered = False
            break  # Stop at first valid detection

        #----------- FALLBACK MODE -----------#
        if fallback_triggered:
            print("[DEBUG] Entering fallback detection mode")
            
            fallback_orange_bounds = ([150, 150, 150], [25, 255, 255])  # Broader orange hue range
            fallback_mask = get_mask(hsv_masked, *fallback_orange_bounds)


            fallback_contours, _ = cv2.findContours(fallback_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            for contour in fallback_contours:
                area = cv2.contourArea(contour)
                if area < 100:
                    continue

                x, y, w, h = cv2.boundingRect(contour)
                cx, cy = x + w // 2, y + h // 2

                cv2.rectangle(rgb_array, (x, y), (x + w, y + h), (0, 0, 255), 2)
                cv2.circle(rgb_array, (cx, cy), 3, (255, 0, 0), -1)
                text = f"({cx}, {cy})"
                cv2.putText(rgb_array, text, (cx + 10, cy - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

                # Save computed vector

                self.balldir, self.truedist, self.x_comp, self.y_comp = compute_vector(self.center, cx, cy)
                self.sees_ball = True
                print(f"[FALLBACK] Ball estimated at ({cx}, {cy})")
                break  # Use the first one detected


    def getballdata(self):
        with self.lock:
            return self.balldir, self.truedist, self.x_comp, self.y_comp
        
        
        #print(f"[send_vector] Updated: dir={balldir:.2f}, x_comp={x_comp:.2f}, y_comp={y_comp:.2f}")