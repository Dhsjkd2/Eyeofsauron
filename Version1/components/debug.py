import logging
import asyncio
import websockets
import os

"""
A simple library that spawns a debug thread that responds to SauronLink via websockets

Serves all instructions from it as well as monitors the system (Supposed to be idle)

Spawns a seperate python instance and communicates to main task via pipes. This should not block the main task at all.

The main task will just have a task to handle the pipe requests (system data, cmds, etc.)
"""

""" --- THREAD TASKS --- """

async def _ws_run(url:str, inbox, outbox, ping_interval, ping_timeout):
        # WS thread
        async with websockets.connect(url,
                                      ping_timeout=ping_timeout,
                                      ping_interval=ping_interval,
                                      max_queue = None,
                                      close_timeout = 0.5) as ws:
            async def _tx():
                ...
            
            async def _rx():
                ...
            
            await asyncio.gather(_tx(), _rx())
        
async def _debug_thread():
    # First apply resource limit (memory, cpu)
    try:
        import resource
        
        # Set max resource limit
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (256,256))
        except Exception:
            pass
        
        # Set task to nice (less priority / cpu time)
        try:
            os.nice(10)
        except Exception:
            pass
            
        # Local logging
        logging.basicConfig(level=logging.INFO, format="[debug-thread] %(levelname)s: %(message)s")

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        inbox = asyncio.Queue(maxsize=256) # TX
        outbox = asyncio.Queue(maxsize=256) # RX
        stop = asyncio.Event()

    except Exception:
        pass

""" --- CLASSES --- """

class DebugThread:
    def __init__(self, url:str, port:int):
        # Before saving url and port, check validity of them first
        if():
            ...
        self.host_url = url
        self.host_port = port
    
    def connect():
        ...
    

    