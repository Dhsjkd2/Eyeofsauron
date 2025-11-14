#include "camera.h"
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <memory.h>
#include <sysexits.h>
#include <cjson/cJSON.h>

#include <sys/types.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>

#include "bcm_host.h"
#include "interface/vcos/vcos.h"

#include "interface/mmal/mmal.h"
#include "interface/mmal/mmal_logging.h"
#include "interface/mmal/mmal_buffer.h"
#include "interface/mmal/util/mmal_util.h"
#include "interface/mmal/util/mmal_util_params.h"
#include "interface/mmal/util/mmal_default_components.h"
#include "interface/mmal/util/mmal_connection.h"

#include "RaspiCommonSettings.h"
#include "RaspiCamControl.h"
#include "RaspiPreview.h"
#include "RaspiCLI.h"
#include "RaspiHelpers.h"
#include "RaspiGPS.h"

#include <semaphore.h>

static RASPICAM_CAMERA_PARAMETERS cameraParameters;
static RASPICAMCOMMONSETTINGS_PARAMETERS commonSettings;
static MMAL_COMPONENT_T *cameraComponent;
static MMAL_POOL_T *camera_pool;


static MMAL_STATUS_T create_camera_component(){
    /* Boilerplate code taken from RaspiVidYUV.c */
    MMAL_COMPONENT_T *camera = 0;
    MMAL_ES_FORMAT_T *format;
    MMAL_PORT_T *camera_preview_port = NULL, *camera_video_port = NULL, *camera_still_port = NULL;
    MMAL_STATUS_T status;
    MMAL_POOL_T *pool;

    status = mmal_component_create(MMAL_COMPONENT_DEFAULT_CAMERA, &camera);

    if(status != MMAL_SUCCESS){
        vcos_log_error("Failed to create camera component");
        goto error;
    }

    MMAL_PARAMETER_INT32_T param = {
        { MMAL_PARAMETER_CAMERA_NUM, sizeof(param) },
        0
    };
    
    status = mmal_port_parameter_set(camera->control, &param.hdr);

    if (status != MMAL_SUCCESS){
        vcos_log_error("Could not select camera : error %d", status);
        goto error;
    }

    if (!camera->output_num){
        status = MMAL_ENOSYS;
        vcos_log_error("Camera doesn't have output ports");
        goto error;
    }

    status = mmal_port_parameter_set_uint32(camera->control, MMAL_PARAMETER_CAMERA_CUSTOM_SENSOR_CONFIG, 0);

    if (status != MMAL_SUCCESS){
        vcos_log_error("Could not set sensor mode : error %d", status);
        goto error;
    }

    camera_preview_port = camera->output[MMAL_CAMERA_PREVIEW_PORT];
    camera_video_port = camera->output[MMAL_CAMERA_VIDEO_PORT];
    camera_still_port = camera->output[MMAL_CAMERA_CAPTURE_PORT];

    status = mmal_port_enable(camera->control, NULL);

    if(status != MMAL_SUCCESS){
        vcos_log_error("Failed to enable control port : error %d", status);
        goto error;
    }

    MMAL_PARAMETER_CAMERA_CONFIG_T cam_config = {
        { MMAL_PARAMETER_CAMERA_CONFIG, sizeof(cam_config) },
        .max_stills_w = 3280,
        .max_stills_h = 2464,
        .stills_yuv422 = 0,
        .one_shot_stills = 0,
        .max_preview_video_w = 1920,
        .max_preview_video_h = 1080,
        .num_preview_video_frames = 3,
        .stills_capture_circular_buffer_height = 0,
        .fast_preview_resume = 0,
        .use_stc_timestamp = MMAL_PARAM_TIMESTAMP_MODE_RESET_STC
    };
    mmal_port_parameter_set(camera->control, &cam_config.hdr);

    // We are only using the video port
    format = camera_video_port->format;


    if(cameraParameters.shutterspeed > 6000000){
        MMAL_PARAMETER_FPS_RANGE_T fps_range = {
            {},
            {},
            {},
        };
        mmal_port_parameter_set(camera_video_port, &fps_range.hdr);
    }else if(cameraParameters.shutterspeed > 1000000){
        MMAL_PARAMETER_FPS_RANGE_T fps_range = {
            {},
            {},
            {},
        };
        mmal_port_parameter_set(camera_video_port, &fps_range.hdr);
    }
    // RGB format:
    format->encoding = mmal_util_rgb_order_fixed(camera_still_port) ? MMAL_ENCODING_RGB24 : MMAL_ENCODING_BGR24;
    format->encoding_variant = 0;
    // YUV format:
    /*
    format->encoding = MMAL_ENCODING_I420;
    format->encoding_variant = MMAL_ENCODING_I420;
    */
    format->es->video.width = VCOS_ALIGN_UP(state->common_settings.width, 32);
    format->es->video.height = VCOS_ALIGN_UP(state->common_settings.height, 16);
    format->es->video.crop.x = 0;
    format->es->video.crop.y = 0;
    format->es->video.crop.width = state->common_settings.width;
    format->es->video.crop.height = state->common_settings.height;
    format->es->video.frame_rate.num = state->framerate;
    format->es->video.frame_rate.den = VIDEO_FRAME_RATE_DEN;

    status = mmal_port_format_commit(camera_video_port);

    if(status != MMAL_SUCCESS){
        vcos_log_error("camera video format couldn't be set");
        goto error;
    }

    if(camera_video_port->buffer_num < VIDEO_OUTPUT_BUFFERS_NUM)
        camera_video_port->buffer_num = VIDEO_OUTPUT_BUFFERS_NUM;
    
    status = mmal_port_parameter_set_boolean(camera_video_port, MMAL_PARAMETER_ZERO_COPY, MMAL_TRUE);
    
    if(status != MMAL_SUCCESS){
        vcos_log_error("couldn't set zero copy");
        goto error;
    }

    status = mmal_component_enable(camera);

    if(status != MMAL_SUCCESS){
        vcos_log_error("camera component couldn't be enabled");
        goto error;
    }

    raspicamcontrol_set_all_parameters(camera, &cameraParameters);

    pool = mmal_port_pool_create(camera_video_port, camera_video_port->buffer_num, camera_video_port->buffer_size);

    if(!pool){
        vcos_log_error("Failed to create buffer header pool for camera video port %s", camera_video_port->name);
    }

    camera_pool = pool;
    cameraComponent = camera;

    return status;

    error:

    if(camera){
        mmal_component_destroy(camera);
        camera = NULL;
        return status;
    }
    return status;
}

static void camera_buffer_callback(MMAL_PORT_T *port, MMAL_BUFFER_HEADER_T *buffer){
    // should be used to push the frame to the processing 
}


void init_camera(camera_endpoint_t camera_endpoint){
    /*
    To-do:
    1. Add config file parser (to set-up camera preferences)
    2. 
    */
    switch(camera_endpoint){
        case camera_front:
            // Set front camera parameters + port
            break;
        case camera_mirror:
            // Set mirror camera parameters + port
            break;
        default:
            // Set mirror camera parameter + port (assume no front camera)
            break;
    }

    bcm_host_init();

    // more init (set-up camera parameters, etc.)

    get_sensor_defaults();

    create_camera_component();

    MMAL_STATUS_T status;

    status = mmal_port_enable(, camera_buffer_callback);

    if(status != MMAL_SUCCESS){
        vcos_log_error("Failed to enable camera video port");
        goto error;
    }

    // Send all the buffers to the camera video port
    {
        int num = mmal_queue_length(camera_pool->queue);
        int q;
        for(q=0; q<num; q++){
            MMAL_BUFFER_HEADER_T *buffer = mmal_queue_get(camera_pool->queue);

            if(!buffer){
                vcos_log_error("Unable to get a required buffer %d from pool queue", q);
            }

            if(mmal_port_send_buffer(, buffer) != MMAL_SUCCESS){
                vcos_log_error("Unable to send a buffer to camera video port (%d)", q);
            }
        }
    }

    return;

    error:
    // Cleanup

}

void destroy_camera(void){
    // Stop recording first
    if(mmal_port_parameter_set_boolean(, MMAL_PARAMETER_CAPTURE, MMAL_FALSE) != MMAL_SUCCESS){
        // Handle error

    }
    check_disable_port();
    // Free up camera resources
    if(cameraComponent != NULL){
        mmal_component_disable(cameraComponent);
        mmal_component_destroy(cameraComponent);
        cameraComponent = NULL;
    }
}

void camera_start_recording(void){
    for(;;){
        if(mmal_port_set_boolean(, MMAL_PARAMETER_CAPTURE, MMAL_TRUE) != MMAL_SUCCESS){
            // Handle error
        }

        for(;;){
            // Don't hog CPU
            vcos_sleep(10000);
        }
    }
}