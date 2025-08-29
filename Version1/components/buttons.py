from enum import Enum, auto
from dataclasses import dataclass, field

@dataclass
class Command(Enum):
    YAW_RESET = auto()
    START_STOP = auto()
    SWITCH_3 = auto()
    SWITCH_4 = auto()

@dataclass(frozen=True)
class ButtonsEvent:
    cmd: list[Command]

class Buttons:
    def __init__(self):
        self.sw1_bit = 0
        self.sw2_bit = 1
        self.sw3_bit = 2
        self.sw4_bit = 3
        self.all_mask = self.sw1_bit | self.sw2_bit | self.sw3_bit | self.sw4_bit

    def decode_buttons(self, bitmask:bytes) -> ButtonsEvent:
        # normalise input
        if isinstance(bitmask, (bytes, bytearray)):
            raw = bitmask[0]
        else:
            raw = bitmask & 0xFF
        
        # decoded commands
        cmd: list[Command] = []

        if raw & self.sw1_bit:
            cmd.append(Command.START_STOP)
        if raw & self.sw2_bit:
            cmd.append(Command.YAW_RESET)
        if raw & self.sw3_bit:
            cmd.append(Command.SWITCH_3)
        if raw & self.sw4_bit:
            cmd.append(Command.SWITCH_4)
        
        return ButtonsEvent(cmd=cmd)