"""Bounded, timestamp-driven gesture recognition; no Qt, hooks or input recording."""
import math


class Gestures:
    def __init__(self, click_interval=.4, hold_time=.35):
        self.click_interval = click_interval
        self.hold_time = hold_time
        self.last_point = None
        self.last_time = None
        self.velocity = (0.0, 0.0)
        self.press_at = None
        self.press_point = None
        self.held = False
        self.moved = False
        self.clicks = 0
        self.click_deadline = 0.0
        self.click_point = None
        self.stroke_direction = 0
        self.strokes = 0
        self.stroke_distance = 0.0
        self.stroke_start = 0.0
        self.last_pet = -100.0

    def cancel(self):
        self.press_at = None
        self.held = False
        self.clicks = 0
        self.strokes = 0
        self.stroke_distance = 0
        self.stroke_direction = 0
        self.last_point = self.last_time = None
        self.velocity = (0, 0)

    def press(self, now, point):
        if self.press_at is not None:
            return []
        events = []
        if self.clicks and (now >= self.click_deadline or (self.click_point and math.dist(self.click_point, point) > 12)):
            events.append("single" if self.clicks == 1 else "double")
            self.clicks = 0
        if self.click_point and math.dist(self.click_point, point) > 12:
            self.clicks = 0
        self.press_at, self.press_point = now, point
        self.moved = self.held = False
        return events

    def release(self, now, point, dragging=True):
        if self.press_at is None:
            return []
        was_held = self.held
        late_hold = dragging and not was_held and now - self.press_at >= self.hold_time
        self.moved |= math.dist(point, self.press_point) > 6
        self.press_at = None
        self.held = False
        if was_held:
            self.clicks = 0
            return ["release"]
        if late_hold:
            self.clicks = 0
            return ["hold", "release"]
        if self.moved:
            self.clicks = 0
            return []
        self.clicks = min(3, self.clicks + 1)
        self.click_point = point
        self.click_deadline = now + self.click_interval
        if self.clicks == 3:
            self.clicks = 0
            return ["triple"]
        return []

    def advance(self, now, point, hit=False, pet_zone=False, size=128, pet_sensitivity=100, dragging=True):
        events = []
        if self.last_point is not None:
            dt = now - self.last_time
            if .005 <= dt <= .5:
                dx, dy = point[0] - self.last_point[0], point[1] - self.last_point[1]
                self.velocity = (dx / dt, dy / dt)
                speed = math.hypot(*self.velocity)
                gentle = hit and pet_zone and self.press_at is None and 8 < speed < size * 3
                if gentle and abs(dx) > abs(dy) * .65:
                    direction = 1 if dx > 0 else -1
                    self.stroke_distance += abs(dx)
                    if self.stroke_start == 0 or now - self.stroke_start > 4:
                        self.stroke_start, self.strokes = now, 0
                    if self.stroke_direction and direction != self.stroke_direction and self.stroke_distance > size * .08:
                        self.strokes += 1
                        self.stroke_distance = 0
                    self.stroke_direction = direction
                    required = max(2, round(3 * 100 / pet_sensitivity))
                    if self.strokes >= required and now - self.stroke_start >= .6 and now - self.last_pet > 1.2:
                        events.append("pet")
                        self.last_pet = now
                        self.strokes = 0
                elif not hit or speed > size * 5:
                    self.strokes = 0; self.stroke_direction = 0; self.stroke_start = now
            else:
                self.velocity = (0, 0)
        self.last_point, self.last_time = point, now
        if self.press_at is not None:
            self.moved |= math.dist(point, self.press_point) > 6
            if dragging and not self.held and now - self.press_at >= self.hold_time:
                self.held = True
                self.clicks = 0
                events.append("hold")
        if self.clicks and self.press_at is None and now >= self.click_deadline:
            events.append("single" if self.clicks == 1 else "double")
            self.clicks = 0
        return events
