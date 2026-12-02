from dataclasses import dataclass
from enum import Enum


class Surface(str, Enum):
    BOTTOM = "bottom"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    AIR = "air"


@dataclass
class Area:
    x: float
    y: float
    width: float
    height: float


@dataclass
class Character:
    # Position is the bottom-centre anchor, in Qt logical desktop pixels.
    x: float = 200
    y: float = 200
    vx: float = 0
    vy: float = 0
    facing: int = 1
    surface: Surface = Surface.BOTTOM
    action: str = "idle"
    size: int = 128

    @property
    def half_width(self):
        return self.size * .43

    @property
    def height(self):
        return self.size * .90
