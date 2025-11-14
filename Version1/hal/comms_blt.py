import asyncio, socket, contextlib, subprocess, os, time
from enum import Enum, IntEnum
from typing import Optional, Dict, Tuple, List
from sh import bluetoothctl

AF_BT = getattr(socket, "AF_BLUETOOTH", 31)
BTPROTO_RFCOMM = getattr(socket, "BTPROTO_RFCOMM", 3)

class CommsEndpoint(Enum):
    """
    Enum class to choose the endpoint of the comms
    """
    ENDPOINT_DEBUGGER = 1
    ENDPOINT_ROBOT = 2

class MessageID(Enum):
    MSG_DEBUGGER = 0xFE
    MSG_ROBOT = 0xF0
    MSG_ROBOT_PING = 0x10

class BLTChannel:
    """
    Basic SPP that configures the Pi as a slave. Can set communication end-point as it needs to talk to both a laptop/debugger (if connected) or the other robot
    Required by the debugger (log) + inter-robot comms.

    Packet format:
    [0xAA][Header (MSG ID)][Message Length (PB)][Data][Checksum][0x0A]
    """
    def __init__(self, dev_name="Eye of Sauron 1", channels=CommsEndpoint | Dict[CommsEndpoint], max_clients=4):
        self.name = dev_name
        self.client_no = max_clients
        self.channel = channels
        self._clients: list[socket.socket] = []
        self.tasks = []
        self.callbacks_rx = []
        self.callbacks_tx = []
        # Each client has their own asyncio queue for data transmission
        self.debug_queue = asyncio.Queue(maxsize=10)
        self.client_data_queues = list[asyncio.Queue]
    
    async def start(self):
        ...
    
    async def stop(self):
        ...
    
    async def await_clients(self):
        ...
    
    async def main_task(self):
        ...
    
    async def client_rx(self):
        try:
            while True:
                # RX part

                for rx_callback in self.callbacks_rx:
                    rx_callback()

                # TX part

                for tx_callback in self.callbacks_tx:
                    tx_callback()
        except:
            pass
    
    def add_callback_rx(self, callback):
        """
        Appends a callback function to the list.
        These functions are executed on successful RX
        These must not be blocking otherwise it will cause the loop to slow down
        """
        self.callbacks_rx.append(callback)
    
    def add_callback_tx(self, callback):
        """
        Appends a callback function to the list.
        These functions are executed on successful TX
        These must not be blocking otherwise it will cause the loop to slow down
        """
        self.callbacks_tx.append(callback)
    
    def clr_callbacks(self):
        """
        Removes all RX and TX callback functions
        """
        self.callbacks_rx = []
        self.callbacks_tx = []
    