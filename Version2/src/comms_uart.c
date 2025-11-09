#include <stdlib.h>
#include <comms_uart.h>
#include <log/log.h>
#include <nanopb/pb.h>
#include <nanopb/pb_common.h>
#include <nanopb/pb_decode.h>
#include <nanopb/undercarriage.pb.h>
#include <rpa_queue/rpa_queue.h>

#define MAX_PACKET_SIZE 256
#define MAX_QUEUE_SIZE 6
#define MAX_TRIES_PACKET 5

#define UART_LOCK pthread_mutex_lock(&uart_mutex);
#define UART_UNLOCK pthread_mutex_unlock(&uart_mutex);

#if defined(_WIN32)

    

#elif defined(__linux__)

    /*

    Design documentation:

    This library will (after calling the init function) spawn a thread that will handle ALL the RX/TX via the USB port to the undercarriage.
    This is to ensure that there are no mutexes needed on the actual file descriptor which is used to send data via the serial port. All data 
    is stored in a queue which, in every loop, will be taken out by the thread and sent / recieved. Simultaneously, another thread (not in this file)
    will remove data from the RX queue and process it and store it in the global structure.

    */

    // Static variables
    static int serial_port;
    static rpa_queue_t tx_queue;
    static rpa_queue_t rx_queue;
    static pthread_t thread_handle;
    static const pthread_attr_t thread_config = {0};

    // Shared
    pthread_mutex_t uart_mutex = NULL;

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

    // Thread worker task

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
            int tries = 0;

            UndercarriageInfo rx_packet;

            if(!pb_decode(&stream, UndercarriageInfo_msg, &rx_packet)){
                log_error("Failed to decode packet from undercarriage! Error: %s", PB_GET_ERROR(&stream));
            }else{
                retry:
                if(!rpa_queue_trypush(&rx_queue, (void*) &rx_packet)){
                    // Don't block here for too long. Max tries can be defined via the macro
                    if(tries < MAX_TRIES_PACKET){
                        goto retry;
                    }
                }
            }


            // Write
            UART_LOCK
            if(!rpa_queue_empty(&tx_queue)){
                int num_packets = rpa_queue_size(&tx_queue);
                // Realistically the loop is really bad (makes critical section long), but for now it's okay
                for(int i = 0; i < num_packets; i++){
                    // Changed logic. To maintain consistent size, store the raw struct
                    // Encode + send here
                    UndercarriageCMD * cmd;
                    if(!rpa_queue_pop(&tx_queue, (void**) &cmd)){
                        log_error("Failed to pop packet from TX queue! Skipping this one...");
                        continue;
                    }

                    // Encode
                    uint8_t tx_buffer[MAX_PACKET_SIZE];
                    pb_ostream_t ostream = pb_ostream_from_buffer(tx_buffer, MAX_PACKET_SIZE);

                    if(!pb_encode(&ostream, UndercarriageCMD_msg, cmd)){
                        log_error("Failed to encode packet for undercarriage! Error: %s", PB_GET_ERROR(&ostream));
                        continue;
                    }

                    // Send via UART
                    uint8_t output_buffer[MAX_PACKET_SIZE];

                    output_buffer[0] = 0xAA; // Start byte
                    output_buffer[1] = ostream.bytes_written; // Packet length
                    memcpy(&output_buffer[2], tx_buffer, ostream.bytes_written); // Data
                    // Calculate checksum
                    output_buffer[2 + ostream.bytes_written] = 0; // Placeholder for checksum
                    output_buffer[3 + ostream.bytes_written] = 0x0A; // End byte
                    
                    ssize_t bytes_written = write(fd, output_buffer, 4 + ostream.bytes_written);
                    if(bytes_written < 0){
                        log_error("Failed to write packet to undercarriage! Error: %s", strerror(errno));
                        continue;
                    }
                }
            }
            UART_UNLOCK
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
        if(!rpa_queue_create(&tx_queue, MAX_QUEUE_SIZE * sizeof(UndercarriageCMD)) && !rpa_queue_create(&rx_queue, MAX_QUEUE_SIZE * sizeof(UndercarriageInfo))){
            log_error("Failed to create TX queue!");
            goto error;
        }

        // Initialise UART mutex
        if(uart_mutex == NULL){
            pthread_mutex_init(&uart_mutex, NULL); // default attributes (don't care)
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
        log_info("Closing UART channel");
        // Cancel the worker thread first
        pthread_cancel(thread_handle);

        // Destroy the queues
        rpa_queue_destroy(&rx_queue);
        rpa_queue_destroy(&tx_queue);

        // Free queue memory
        rpa_queue_free(&rx_queue);
        rpa_queue_free(&tx_queue);

        // Finally, close the serial port
        close(serial_port);
    }

    void set_comm_data(UndercarriageCMD* cmd){
        /*
        Pushes a packet to the internal buffer to be sent via UART

        This function will block
        */
        if(!rpa_queue_push(&tx_queue, (void*) cmd)){
            log_error("TX queue full! Dropping packet...");
        }
    }

#endif

