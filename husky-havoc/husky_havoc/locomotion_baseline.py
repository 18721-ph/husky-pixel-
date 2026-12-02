"""0.3.0 physics control group; retained for reproducible locomotion experiments."""
from .model import Area, Character, Surface
from .dynamic_surface import DynamicSurfaces


class BaselinePhysics:
    gravity = 1000.0
    acceleration = 600.0

    def __init__(self):
        self.surfaces = DynamicSurfaces()

    def bounds(self, pet: Character, area: Area):
        half = min(pet.half_width, area.width / 2)
        return (area.x + half, area.x + area.width - half,
                area.y + min(pet.height, area.height), area.y + area.height)

    def rescue(self, pet: Character, area: Area):
        left, right, top, bottom = self.bounds(pet, area)
        pet.x = max(left, min(right, pet.x))
        pet.y = max(top, min(bottom, pet.y))
        if pet.surface == Surface.BOTTOM:
            self.surfaces.follow(pet, area)
        elif pet.surface == Surface.TOP:
            pet.y = top
        elif pet.surface == Surface.LEFT:
            pet.x = left
        elif pet.surface == Surface.RIGHT:
            pet.x = right

    def jump(self, pet: Character, speed=440):
        pet.surface = Surface.AIR
        pet.vy = -speed

    def step(self, pet: Character, area: Area, dt: float, target_vx=0):
        """Caller uses fixed steps; clamp defensively after suspend/resume."""
        dt = max(0, min(dt, 1 / 30))
        left, right, top, bottom = self.bounds(pet, area)
        events = []
        if pet.surface in (Surface.BOTTOM, Surface.AIR):
            change = max(-self.acceleration * dt, min(self.acceleration * dt, target_vx - pet.vx))
            pet.vx += change
            pet.x += pet.vx * dt
        if pet.surface == Surface.AIR:
            previous_y = pet.y
            pet.vy += self.gravity * dt
            pet.y += pet.vy * dt
            landing = self.surfaces.landing(pet.x, previous_y, pet.y, area) if pet.vy >= 0 else None
            if landing:
                pet.y, pet.vy, pet.surface = landing.y, 0, Surface.BOTTOM
                self.surfaces.support = landing.key or None
                events.append("land")
            elif pet.y < top:
                pet.y = top
                pet.vy = max(0, pet.vy)
        elif pet.surface in (Surface.LEFT, Surface.RIGHT):
            pet.y += pet.vy * dt
            if pet.y <= top:
                pet.y, pet.vy, pet.surface = top, 0, Surface.TOP
                events.append("hang")
            elif pet.y >= bottom:
                pet.y, pet.vy, pet.surface = bottom, 0, Surface.BOTTOM
                events.append("land")
        if pet.x <= left or pet.x >= right:
            pet.x = max(left, min(right, pet.x))
            if pet.vx:
                pet.facing = 1 if pet.x <= left else -1
                pet.vx = 0
                events.append("wall")
        self.rescue(pet, area)
        return events
