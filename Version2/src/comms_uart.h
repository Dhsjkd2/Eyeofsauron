#pragma once

#include <stdio.h>


typedef struct {
    ...
}uart_data_t;


#ifdef _WIN32
    #include <windows.h>

    // Initialises the UART port via a USB port 
    void init_uart();

    // Closes the UART port
    void close_uart();

    // Pushes a packet to the internal buffer to be sent via UART
    void set_comm_data();

#endif
#ifdef __linux__
    #include <fcntl.h>
    #include <errno.h>
    #include <termios.h>
    #include <unistd.h>
    #include <string.h> 
    #include <pthread.h>

    // Initialises the UART port via a USB port 
    void init_uart();

    // Closes the UART port
    void close_uart();

    // Pushes a packet to the internal buffer to be sent via UART
    void set_comm_data();

#endif

