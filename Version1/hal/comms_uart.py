import serial
import asyncio
from threading import Lock
import proto.camera_data_pb2 as cam_data
from dataclasses import dataclass
from enum import Enum, auto
from components import buttons

# the code needs to be non-blocking hence the async

#UNDERCARRIAGE_PORT = '/dev/ttyUSB0' # temporary, only for testing
UNDERCARRIAGE_PORT = 'COM6'

class MessageType(Enum):
    UNDERCARRIAGE_CMD = auto()
    UNDERCARRIAGE_INFO = auto()
    UNDERCARRIAGE_BTNS = auto()

class UARTChannel:
    def __init__(self, baud:int, commport:str, par=None, robot=None):
        self.comm_port = serial.Serial(port=commport, baudrate=baud, bytesize=serial.EIGHTBITS, parity=serial.PARITY_NONE, stopbits=1, write_timeout=0.05, timeout=0.01)
        self.tx_queue = asyncio.Queue(maxsize=1) # holds only the latest command, not a backlog
        self.rx_data = None
        self.rx_btns = None
        if 'output_struct' not in robot:
            raise AttributeError("Output data structure not found in robot")
        if 'data_lock' not in robot:
            raise AttributeError("Did not initialise / pass in a data lock for the main robot struct")
        self.data_lock = robot['data_lock']
        self.output_struct = robot['output_struct']
        self.tx_notification = asyncio.Event()
        self.crc_table = [0x00,0x97,0xB9,0x2E,0xE5,0x72,0x5C,0xCB,
            0x5D,0xCA,0xE4,0x73,0xB8,0x2F,0x01,0x96,
            0xBA,0x2D,0x03,0x94,0x5F,0xC8,0xE6,0x71,
            0xE7,0x70,0x5E,0xC9,0x02,0x95,0xBB,0x2C,
            0xE3,0x74,0x5A,0xCD,0x06,0x91,0xBF,0x28,
            0xBE,0x29,0x07,0x90,0x5B,0xCC,0xE2,0x75,
            0x59,0xCE,0xE0,0x77,0xBC,0x2B,0x05,0x92,
            0x04,0x93,0xBD,0x2A,0xE1,0x76,0x58,0xCF,
            0x51,0xC6,0xE8,0x7F,0xB4,0x23,0x0D,0x9A,
            0x0C,0x9B,0xB5,0x22,0xE9,0x7E,0x50,0xC7,
            0xEB,0x7C,0x52,0xC5,0x0E,0x99,0xB7,0x20,
            0xB6,0x21,0x0F,0x98,0x53,0xC4,0xEA,0x7D,
            0xB2,0x25,0x0B,0x9C,0x57,0xC0,0xEE,0x79,
            0xEF,0x78,0x56,0xC1,0x0A,0x9D,0xB3,0x24,
            0x08,0x9F,0xB1,0x26,0xED,0x7A,0x54,0xC3,
            0x55,0xC2,0xEC,0x7B,0xB0,0x27,0x09,0x9E,
            0xA2,0x35,0x1B,0x8C,0x47,0xD0,0xFE,0x69,
            0xFF,0x68,0x46,0xD1,0x1A,0x8D,0xA3,0x34,
            0x18,0x8F,0xA1,0x36,0xFD,0x6A,0x44,0xD3,
            0x45,0xD2,0xFC,0x6B,0xA0,0x37,0x19,0x8E,
            0x41,0xD6,0xF8,0x6F,0xA4,0x33,0x1D,0x8A,
            0x1C,0x8B,0xA5,0x32,0xF9,0x6E,0x40,0xD7,
            0xFB,0x6C,0x42,0xD5,0x1E,0x89,0xA7,0x30,
            0xA6,0x31,0x1F,0x88,0x43,0xD4,0xFA,0x6D,
            0xF3,0x64,0x4A,0xDD,0x16,0x81,0xAF,0x38,
            0xAE,0x39,0x17,0x80,0x4B,0xDC,0xF2,0x65,
            0x49,0xDE,0xF0,0x67,0xAC,0x3B,0x15,0x82,
            0x14,0x83,0xAD,0x3A,0xF1,0x66,0x48,0xDF,
            0x10,0x87,0xA9,0x3E,0xF5,0x62,0x4C,0xDB,
            0x4D,0xDA,0xF4,0x63,0xA8,0x3F,0x11,0x86,
            0xAA,0x3D,0x13,0x84,0x4F,0xD8,0xF6,0x61,
            0xF7,0x60,0x4E,0xD9,0x12,0x85,0xAB,0x3C]
        self.tasks = [self.camera_task, self.tx_helper]

    def get_crc(self, crc: int, msg:bytes) -> bytes:
        # based off the one used on the esp32
        # maybe convert the message input to bytes?
        for byte in msg:
            crc ^= byte
            crc = self.crc_table[crc & 0xFF]
        return crc

    async def uart_comms_write(self, data: bytes=None, delay: int=0):
        # assumes the data has already been encoded with PB
        # before it actually writes, need to recieve a ready byte from the ESP32
        # this way we don't need the silly CTS/RTS pins
        while True:
            try:
                data = await self.tx_queue.get()
            except asyncio.QueueEmpty:
                continue
            
            if(self.comm_port.is_open == False):
                print("Serial port not open...")
                continue # return an error if the port isn't open
            #asyncio.await_for_ms(self.uart_comms_read(1), 100)
            await asyncio.sleep(delay)
            try:
                print(f"Sending data! Data: {data.hex()}")
                self.comm_port.write(data)
                self.comm_port.flush() # need to flush the TX FIFO to ensure the data has actually been sent by the system API
            except:
                # flush the FIFO if any issues occur
                self.comm_port.reset_output_buffer()
                print("UART TX issue. Reseting TX buffer")

    async def uart_write_test(self):
        if(self.comm_port.is_open == False):
            ...
        try:
            await self.comm_port.write(self.tx_queue.get())
            self.comm_port.flush()
        except:
            self.comm_port.reset_output_buffer()
    

    def uart_comms_read(self):
        if(self.comm_port.is_open == False):
            print("Serial port not open...")
            return # return an error if the port isn't open
        try:
            while True:
                start_byte = self.comm_port.read(size=1)
                if start_byte != b'\xAA':
                    continue
                else:
                    break
            pb_type_raw = self.comm_port.read(size=1)    
            pb_len_raw = self.comm_port.read(size=1)
            if len(pb_len_raw) != 1:
                raise IOError("Failed to read pb length")
            pb_len = pb_len_raw[0]

            data = self.comm_port.read(size=pb_len)
            checksum = self.comm_port.read(size=1)[0]
            calculated_checksum = self.get_crc(0, data)
            if(checksum != calculated_checksum):
                raise ValueError(f"Checksum mismatch. Calculated: {calculated_checksum}. Got: {checksum}")
            if(pb_type_raw == b'\x1c'):
                msg = cam_data.UndercarriageInfo()
                msg.ParseFromString(data)
                self.rx_data = msg # assign data
            elif(pb_type_raw == b'\x1d'):
                # Buttons
                msg = cam_data.UndercarriageBtns()
                msg.ParseFromString(data)
                self.rx_btns = msg
                
        except:
            # flush the FIFO if any issues occur
            self.comm_port.reset_input_buffer()
            print("Error reading data...")
            

    def set_comms_data(self, msg_type, msg=None, **kwargs):
        """
        Frame: [0xAA][len][payload][crc8]['\n'].
        Accepts:
        - msg=cam_data.UndercarriageCMD / UndercarriageInfo, and/or
        - kwargs to set/override fields.
        """
        if msg is None:
            if msg_type == MessageType.UNDERCARRIAGE_CMD:
                msg = cam_data.UndercarriageCMD()
                defaults = {
                    "desired_colour": 0xFFFFFFFF,
                    "move_dir": 0.0, "move_pwr": 0.0,
                    "x_comp": 0.0, "y_comp": 0.0,
                    "control": False, "running": False,
                    "desired_threshold": -1.0,
                }
            elif msg_type == MessageType.UNDERCARRIAGE_INFO:
                msg = cam_data.UndercarriageInfo()
                defaults = {}
            else:
                raise ValueError(f"Unsupported message type: {msg_type}")
            fields = {**defaults, **kwargs}
        else:
            if msg_type == MessageType.UNDERCARRIAGE_CMD and not isinstance(msg, cam_data.UndercarriageCMD):
                raise TypeError("msg must be UndercarriageCMD for UNDERCARRIAGE_CMD")
            if msg_type == MessageType.UNDERCARRIAGE_INFO and not isinstance(msg, cam_data.UndercarriageInfo):
                raise TypeError("msg must be UndercarriageInfo for UNDERCARRIAGE_INFO")
            fields = kwargs

        # Apply fields (convert bytes→int for uints)
        for name, val in fields.items():
            if not hasattr(msg, name):
                raise ValueError(f"Message {msg_type} has no field '{name}'")
            fdesc = msg.DESCRIPTOR.fields_by_name[name]
            if fdesc.type in (fdesc.TYPE_INT32, fdesc.TYPE_INT64, fdesc.TYPE_UINT32, fdesc.TYPE_UINT64) and isinstance(val, (bytes, bytearray)):
                val = int.from_bytes(val, "little")
            setattr(msg, name, val)

        payload = msg.SerializeToString()
        if len(payload) > 255:
            raise ValueError(f"Payload too large for 1-byte length: {len(payload)}")

        crc = self.get_crc(0, payload)  # your CRC-8 already returns 0..255
        packet = b"\xAA" + bytes([len(payload)]) + payload + bytes([crc]) + b"\n"

        # Always keep only the most recent command - drop any stale, unsent packet
        # rather than letting it queue up and get sent ahead of the current one.
        while not self.tx_queue.empty():
            try:
                self.tx_queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        try:
            self.tx_queue.put_nowait(packet)
        except asyncio.QueueFull:
            pass


    def close_comms(self):
        # need to call this
        self.comm_port.close()
    
    async def camera_task(self):
        try:
            while True:
                try:
                    # write
                    data = None
                    try:
                        data = await asyncio.wait_for(self.tx_queue.get(), timeout=0.05)
                    except:
                        ...
                    if(self.comm_port.is_open and data):
                        await asyncio.to_thread(self.comm_port.write, data)
                        await asyncio.to_thread(self.comm_port.flush)
                        self.tx_queue.task_done()
                    # read
                    if self.comm_port.in_waiting > 0:
                        await asyncio.to_thread(self.uart_comms_read)
                        # telemetrics
                        print(f"Data from undercarriage: yaw: {self.rx_data.yaw}, line direction: {self.rx_data.line_dir}, line distance: {self.rx_data.line_dist}")
                        # update main struct 
                        if self.rx_data is not None:
                            with self.data_lock:
                                self.output_struct.line_dir = float(self.rx_data.line_dir)
                                self.output_struct.line_dist = float(self.rx_data.line_dist)
                                self.output_struct.yaw = float(self.rx_data.yaw)
                                # Copy over the goal targets
                                self.output_struct.target_yellow = bool(self.rx_data.target_yellow)
                                self.output_struct.target_blue = bool(self.rx_data.target_blue)
                                # Lightgates
                                self.output_struct.ball_back = not bool(self.rx_data.ball_front)
                                self.output_struct.ball_front = not bool(self.rx_data.ball_back)
                        if self.rx_btns is not None:
                            with self.data_lock:
                                self.output_struct.buttons.btn_1 = bool(self.rx_btns.btn_1) if self.output_struct.buttons.btn_1 != True else self.output_struct.buttons.btn_1
                                self.output_struct.buttons.btn_2 = bool(self.rx_btns.btn_2) if self.output_struct.buttons.btn_2 != True else self.output_struct.buttons.btn_2
                                self.output_struct.buttons.btn_3 = bool(self.rx_btns.btn_3) if self.output_struct.buttons.btn_3 != True else self.output_struct.buttons.btn_3
                    await asyncio.sleep(0.001)
                except Exception as e:
                    #print(f"Error: {e}")
                    self.comm_port.reset_input_buffer()
                    self.comm_port.reset_output_buffer()
        except asyncio.CancelledError:
            ...

    async def tx_helper(self):
        while True:
            # sleep until recieved the notification
            await self.tx_notification.wait()
            self.tx_notification.clear()
            # grab message from data struct and push to RX/TX task
            with self.data_lock:
                if self.output_struct.output == None:
                    # nothing to send
                    continue
                self.set_comms_data(msg_type=MessageType.UNDERCARRIAGE_CMD, msg=self.output_struct.output)

    def notify_tx_helper(self) -> None:
        """
        Simple helper function to notify the 'tx_helper' function
        """
        self.tx_notification.set()

async def test_task(comms_port:UARTChannel):
    for i in range(10):
        await comms_port.set_comms_data(msg_type=MessageType.UNDERCARRIAGE_CMD, desired_colour=b'\xFF\xFF\xFF\xFF', move_dir=90.0, move_pwr=0.2, x_comp=1.0, y_comp = 0.0, control=True, running=True, desired_threshold=-1.0)
        await asyncio.sleep(0.1)
        await comms_port.set_comms_data(msg_type=MessageType.UNDERCARRIAGE_CMD, desired_colour=b'\xFF\xFF\xFF\xFF', move_dir=180.0, move_pwr=0.2, x_comp=0.0, y_comp = -1.0, control=True, running=True, desired_threshold=-1.0)
        await asyncio.sleep(0.1)
        await comms_port.set_comms_data(msg_type=MessageType.UNDERCARRIAGE_CMD, desired_colour=b'\xFF\xFF\xFF\xFF', move_dir=270.0, move_pwr=0.2, x_comp=1.0, y_comp = 0.0, control=True, running=True, desired_threshold=-1.0)
        await asyncio.sleep(0.1)
        await comms_port.set_comms_data(msg_type=MessageType.UNDERCARRIAGE_CMD, desired_colour=b'\xFF\xFF\xFF\xFF', move_dir=0.0, move_pwr=0.2, x_comp=0.0, y_comp = 1.0, control=True, running=True, desired_threshold=-1.0)
        await asyncio.sleep(0.1)
        await comms_port.set_comms_data(msg_type=MessageType.UNDERCARRIAGE_CMD, desired_colour=b'\xFF\xFF\xFF\xFF', move_dir=-1.0, move_pwr=0.2, x_comp=0.0, y_comp = 0.0, control=True, running=True, desired_threshold=-1.0)
        await asyncio.sleep(0.1)
    
async def main():
    comm_port = UARTChannel(baud=115200, commport=UNDERCARRIAGE_PORT)
    await asyncio.gather(
        comm_port.uart_comms_write(),
        test_task(comm_port)
    )




if __name__ == '__main__':
    
    print("Running the Comms UART test code...")
    asyncio.run(main())

