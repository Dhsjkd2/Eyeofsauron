cmake_minimum_required(VERSION 3.10)
project(Eyeofsauron1 LANGUAGES C CXX ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)


include_directories(lib)


add_executable(${PROJECT_NAME}
                src/main.c src/server.c src/camera.c lib/log/log.c src/comms_uart.c
                lib/nanopb/pb_common.c lib/nanopb/pb_decode.c lib/nanopb/pb_encode.c
                lib/rpa_queue/rpa_queue.c lib/cjson/cJSON.c
)