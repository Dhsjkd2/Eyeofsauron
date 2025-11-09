#pragma once

typedef enum {
    camera_front = 0,
    camera_mirror = 1,
}camera_endpoint_t;

// Set up the camera and necessary resources
void init_camera(camera_endpoint_t camera_endpoint);

// Sets camera into recording mode to continuously capture frames
void camera_start_recording(void);

// Captures the current frame and returns it
void camera_capture_frame();

// Free camera resources
void destroy_camera(void);