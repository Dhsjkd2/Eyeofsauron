import logging
from hal.websocketserver import ...

class WSLogHandler(logging.Handler):
    def __init__(self, ws_server):
        super().__init__()
        self.ws_server = ws_server

    def emit(self, record):
        try:
            log_entry = self.format(record)
            self.ws_server.broadcast(log_entry)
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception:
            self.handleError(record)
        