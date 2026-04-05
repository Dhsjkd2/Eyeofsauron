from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional

class Command(Enum):
    SWITCH_4 = auto()
    SWITCH_5 = auto()
    SWITCH_6 = auto()

@dataclass
class Buttons:
    def __init__(self):
        self.btn_1 = False
        self.btn_2 = False
        self.btn_3 = False