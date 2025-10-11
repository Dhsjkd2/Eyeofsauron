cmake_minimum_required(VERSION 3.10)
project(Eyeofsauron1 LANGUAGES C CXX ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)


include_directories(lib)


add_executable(${PROJECT_NAME}
                src/main.c
                lib/server.c)