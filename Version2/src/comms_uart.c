#include <stdlib.h>
#include <comms_uart.h>
#include <log/log.h>
#include <nanopb/pb.h>
#include <nanopb/pb_common.h>
#include <nanopb/pb_decode.h>
#include <rpa_queue/rpa_queue.h>

#define MAX_PACKET_SIZE 256

#if defined(_WIN32)

    

#elif defined(__linux__)

    static int serial_port;
    static rpa_queue_t tx_queue;
    static rpa_queue_t rx_queue;
    static pthread_t thread_handle;
    static const pthread_attr_t thread_config = {0};

    // Following 2 taken from https://stackoverflow.com/questions/6947413/how-to-open-read-and-write-from-serial-port-in-c
    
    static int set_port_attribs(int port, int baudrate, int parity){
        struct termios tty;
        memset(&tty, 0, sizeof tty);
        if(tcgetattr(port, &tty) != 0){
            log_error("Error %i from tcgetattr: %s\n", errno, strerror(errno));
            return -1;
        }

        cfsetospeed(&tty, baudrate);
        cfsetispeed(&tty, baudrate);

        tty.c_cflag = (tty.c_cflag & ~CSIZE) | CS8;     // 8-bit chars
        // disable IGNBRK for mismatched speed tests; otherwise receive break
        // as \000 chars
        tty.c_iflag &= ~IGNBRK;         // disable break processing
        tty.c_lflag = 0;                // no signaling chars, no echo,
                                        // no canonical processing
        tty.c_oflag = 0;                // no remapping, no delays
        tty.c_cc[VMIN]  = 0;            // read doesn't block
        tty.c_cc[VTIME] = 5;            // 0.5 seconds read timeout

        tty.c_iflag &= ~(IXON | IXOFF | IXANY); // shut off xon/xoff ctrl

        tty.c_cflag |= (CLOCAL | CREAD);// ignore modem controls,
                                        // enable reading
        tty.c_cflag &= ~(PARENB | PARODD);      // shut off parity
        tty.c_cflag |= parity;
        tty.c_cflag &= ~CSTOPB;
        tty.c_cflag &= ~CRTSCTS;

        if (tcsetattr (port, TCSANOW, &tty) != 0){
            log_error("Error %i from tcsetattr: %s\n", errno, strerror(errno));
            return -1;
        }
        return 0;
    }

    static void set_blocking(int port, int should_block){
        struct termios tty;
        memset(&tty, 0, sizeof tty);
        if(tcgetattr(port, &tty) != 0){
            log_error("Error %i from tcgetattr: %s\n", errno, strerror(errno));
            return;
        }
        tty.c_cc[VMIN]  = should_block ? 1 : 0;
        tty.c_cc[VTIME] = 5;            // 0.5 seconds
        if (tcsetattr (port, TCSANOW, &tty) != 0){
            log_error("Error %i setting term attributes: %s\n", errno, strerror(errno));
        }
    }

    // Thread worker

    static void* uart_channel(void* arg){
        log_info("Starting main UART task");
        /*
        Takes in the file descriptor for the opened serial port
        */
        int fd = *(int*) arg;

        for(;;){
            // Check for cancel requests
            pthread_testcancel();

            // Read
            uint8_t start_byte = 0;
            read(fd, &start_byte, 1);

            if(start_byte != 0xAA){
                continue;
            }

            uint8_t packet_len = 0;
            read(fd, &packet_len, 1);

            uint8_t data[packet_len];
            read(fd, &data[0], packet_len);

            uint8_t recv_checksum = 0;
            uint8_t calculated_checksum = 0;

            read(fd, &recv_checksum, 1);
            calculated_checksum = ;

            if(recv_checksum != calculated_checksum){
                // Flush input buffer if checksums don't match
                log_error("Checksum mistmatch! Got: 0x%2x, Calculated: 0x%2x" recv_checksum, calculated_checksum);
                tcflush(fd, TCIFLUSH);
                continue;
            }

            // if no errors, proceed to decode PB packet
            pb_istream_t stream = pb_istream_from_buffer(data, packetlen);

            if(!pb_decode(&stream, )){
                log_error("Failed to decode packet from undercarriage! Error: %s", PB_GET_ERROR(&stream));
            }


            // Write
            // No need to encode + construct packet, just pop from queue and send

            // Check amount of elements in queue. If >0, send all of the packets. Else, continue
        }
    }

    void init_uart(){
        serial_port = open("/dev/ttyUSB0", O_RDWR | O_NOCTTY | O_SYNC);

        if(serial_port < 0){
            log_error("Error %i from opening serial port: %s\n", errno, strerror(errno));
            goto error;
        }else if(!isatty(serial_port)){
            log_error("The file is not a serial port\n");
            goto error;
        }

        // Can customise following parameters as needed

        set_port_attribs(serial_port, B115200, 0);
        set_blocking(serial_port, 0);

        // Initialise TX/RX queues
        if(!rpa_queue_create(&tx_queue, MAX_PACKET_SIZE * 5) && !rpa_queue_create(&rx_queue, MAX_PACKET_SIZE * 5)){
            log_error("Failed to create TX queue!");
            goto error;
        }

        // Once init done, create Pthread with RX/TX worker 
        int status = pthread_create(&thread_handle, &thread_config, uart_channel, &serial_port);

        if(status != 0){
            log_error("Failed to create TX/RX thread! Error: %s", strerror(status));
            goto error:
        }else{
            if(pthread_setname_np(thread_handle, "UART task") != 0){
                log_error("Failed to set name of UART thread! (Non fatal)");
            }
        }
        log_info("Successfully initialised UART channel!");

        error:
        // Error handling
        exit();
    }

    void close_uart(){
        // Cancel the worker thread first


        close(serial_port);
    }

    void set_comm_data(){

    }

#endif

