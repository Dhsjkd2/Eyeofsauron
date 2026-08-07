import numpy as np
import asyncio
import cv2
import threading
from Version1.hal.streaming import StreamingHandler, StreamingOutput, StreamingServer
from picamera2 import Picamera2
from picamera2.encoders import JpegEncoder
from picamera2.outputs import FileOutput
from picamera2.request import MappedArray

class CameraManager:
    def __init__(self, img_size):
        self.port = 8000
        self.img_size = 1000
        self.latest_frame = None
        self.center = (img_size // 2, img_size // 2)
        self.picam2 = Picamera2()
        self.user_call_back = None
        self.output = StreamingOutput()
        self.picam2.configure(self.picam2.create_video_configuration(main={"format": 'RGB888', "size": (self.img_size, self.img_size)}))

        # You can also set camera controls here if needed
        self.picam2.set_controls({
            "AfMode": 0, "LensPosition": 17,
            "AeEnable": False, "ExposureTime": 11000, "AnalogueGain": 3,
            "Contrast": 1, "Saturation": 1.5, "Sharpness": 1.5
        })
        self.server = None
        self.kernel = np.ones((5, 5), np.uint8)
        self.mirror_mask = self._create_mask(self.center, img_size // 2, fill=255)
        self.hole_mask = self._create_mask(self.center, 240, fill=0, invert=True)
        self.tasks = [self.start]

    async def start(self):
        self.picam2.start_recording(JpegEncoder(), FileOutput(self.output))
        address = ('', self.port)
        self.server = StreamingServer(self, address, StreamingHandler)
        server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        server_thread.start()

        try:
            while True:
                await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            self.stop()
    
    def stop(self):
        if(self.server):
            self.server.shutdown()
            self.server.server_close()
        self.picam2.stop_recording()

    def _create_mask(self, center, radius, fill=255, invert=False):
        mask = np.zeros((self.img_size, self.img_size), dtype=np.uint8)
        if invert:
            mask.fill(255)
            cv2.circle(mask, center, radius, fill, -1)
        else:
            cv2.circle(mask, center, radius, fill, -1)
        return mask
    
    def default_cam_callback(self, request):
        with MappedArray(request, "main") as m:
            # convert frame to necessary format
            hsv_frame = cv2.cvtColor(m.array, cv2.COLOR_RGB2HSV)
            if self.user_call_back:
                # pass frame to user call back
                # user callback should contain all of the processing
                self.user_call_back(m.array, hsv_frame)
            
    
    def set_cam_callback(self, user_callback):
        self.user_call_back = user_callback
        self.picam2.pre_callback = self.default_cam_callback