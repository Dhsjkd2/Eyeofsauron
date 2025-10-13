#include <comms_uart.h>
#include <log/log.h>

#if defined(_WIN32)

    

#elif defined(__linux__)

    static int serial_port;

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



        error:
        
    }

    void close_uart(){

    }

    void set_comm_data(){

    }

#endif

