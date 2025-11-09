import cv2
import asyncio
import numpy as np
from typing import Callable, Optional

__all__ = ["get_mask", "filter_contours", "RobotTimer"]

def get_mask(hsv, lower, upper):
    lower = np.array(lower, dtype=np.uint8)
    upper = np.array(upper, dtype=np.uint8)
    if lower[1] > upper[1]: lower[1], upper[1] = upper[1], lower[1]
    if lower[2] > upper[2]: lower[2], upper[2] = upper[2], lower[2]

    if lower[0] > upper[0]:
        mask1 = cv2.inRange(hsv, lower, np.array([180, upper[1], upper[2]], dtype=np.uint8))
        mask2 = cv2.inRange(hsv, np.array([0, lower[1], lower[2]], dtype=np.uint8), upper)
        return cv2.bitwise_or(mask1, mask2)
    return cv2.inRange(hsv, lower, upper)

def filter_contours(contours, min_area, circle_threshold=None):
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue
        if circle_threshold:
            perimeter = cv2.arcLength(cnt, True)
            if perimeter == 0:
                continue
            circularity = 4 * np.pi * area / (perimeter ** 2)
            if circularity < circle_threshold:
                continue
        yield cnt

class RobotTimer:
    def __init__(self, time: float, callback: Callable, auto_reload: bool = False):
        self.timeout = time
        self.callback_function = callback
        self.auto_reload = auto_reload
        self._task: Optional[asyncio.Task] = None
        self._running = False
    
    async def _runner(self):
        try:
            while self._running:
                await asyncio.sleep(self.timeout)
                res = self.callback()
                if asyncio.iscoroutine(res):
                    await res
                if not self.auto_reload:
                    break
        except asyncio.CancelledError:
            pass
    
    def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._runner)

    def stop(self):
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()

    def reset(self):
        self.stop()
        self.start()

    def change_tiemout(self, time: float):
        self.timeout = time
        if self._running:
            self.reset()