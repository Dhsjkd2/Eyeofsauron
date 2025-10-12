#pragma once

// Set up the camera and necessary resources
void init_camera();

// Sets camera into recording mode to continuously capture frames
void camera_start_recording(void);

// Captures the current frame and returns it
void camera_capture_frame();

// Free camera resources
void destroy_camera(void);