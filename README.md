# Overview
This repository holds the firmware for Team I4C's (robocup soccer open) vision system, running on a raspberry pi 5 with a Hailo AI hat

## Structure

1. Ball tracker runs with the Picamera2 callback function, we have set a user one to run our OpenCV script as well as push the data it gets from the detection to the global struct
2. Run our TX/RX main task that interfaces with the undercarriage via Asnycio + other helper tasks (TX helper)
3. Run our FSM update task with the other update tasks via Asnycio

Hi I am Tim