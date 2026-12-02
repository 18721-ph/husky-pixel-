"""Moving supports, separate from immutable animation/renderer assets."""
from dataclasses import dataclass
from .model import Surface


@dataclass(frozen=True)
class Platform:
    key: int
    left: float
    right: float
    y: float


class DynamicSurfaces:
    def __init__(self):
        self.ground = None
        self.platforms = []
        self.support = None
        self.previous_support = None

    def floor(self, area):
        return self.ground if self.ground is not None else area.y + area.height

    def follow(self, pet, area):
        if pet.surface != Surface.BOTTOM: return
        if self.support is not None:
            current = next((p for p in self.platforms if p.key == self.support), None)
            if current and self.previous_support and current.key == self.previous_support.key:
                pet.x += current.left - self.previous_support.left
            self.previous_support = current
            support = next((p for p in self.platforms if p.key == self.support and p.left <= pet.x <= p.right), None)
            if support is None:
                self.support = None; pet.surface = Surface.AIR; pet.vy = 0
            else: pet.y = support.y
        else:
            self.previous_support = None
            pet.y = self.floor(area)

    def landing(self, x, previous_y, y, area):
        candidates = [p for p in self.platforms if p.left <= x <= p.right and previous_y <= p.y <= y]
        floor = self.floor(area)
        if previous_y <= floor <= y: candidates.append(Platform(0, area.x, area.x+area.width, floor))
        if y >= area.y+area.height: candidates.append(Platform(0, area.x, area.x+area.width, floor))
        return min(candidates, key=lambda p: p.y) if candidates else None


def taskbar_floor(area, bars):
    bottom = area.y + area.height
    # Ignore the hidden activation strip (<= 2 logical px); never reserve a guessed height.
    for bar in bars:
        r = bar.rect
        if bar.edge == 3 and r.right > area.x and r.left < area.x+area.width:
            if bottom-2 > r.top >= area.y and r.bottom >= bottom-2:
                bottom = min(bottom, r.top)
    return bottom
