"""Interaction arbitration. Existing animation timing, frames and autonomous choices stay unchanged."""
import math
import random
import time
from collections import deque
from dataclasses import dataclass
from .gestures import Gestures
from .model import Surface


@dataclass
class Relationship:
    trust: float = .5
    excitement: float = 0
    attention: float = 0
    annoyance: float = 0

    def evolve(self, dt):
        self.excitement = max(0, self.excitement - dt * .025)
        self.attention = max(0, self.attention - dt * .015)
        self.annoyance = max(0, self.annoyance - dt * .04)
        self.trust += (.5 - self.trust) * min(1, dt * .001)


@dataclass
class Step:
    action: str
    duration: float | None = None
    facing: int = 0


class InteractionController:
    def __init__(self, companion, click_interval=.4, seed=None):
        self.c = companion
        self.gestures = Gestures(click_interval)
        # Independent RNG preserves the original autonomous decision stream.
        self.rng = random.Random(seed)
        self.relationship = Relationship()
        self.steps = deque(maxlen=4)
        self.current = None
        self.step_until = 0
        self.sequence_until = 0
        self.pending = None  # At most one deferred explicit click, with expiry.
        self.cooldowns = {}
        self.last_click = -100.0
        self.chase_origin = None
        self.chase_until = 0
        self.pointer = (0, 0)
        self.grab_offset = (0, 0)
        self.preparing_hold = False

    @property
    def busy(self):
        return bool(self.current or self.steps or self.chase_origin or self.c.dragging or self.preparing_hold)

    def safe(self):
        c = self.c
        return (not c.dragging and c.pet.surface == Surface.BOTTOM
                and not c.motion.busy
                and c.pet.action != "land"
                and (c.controller.clip.interruptible or c.controller.finished))

    def blocked(self):
        c = self.c
        return c.paused or c.hidden or c.suppressed

    def press(self, point, now=None):
        if not self.c.settings.interaction or self.blocked(): return
        now = time.monotonic() if now is None else now
        self.pointer = point
        self.c.overlay.effect = '↗'; self.c.effect_until = self.c.clock + .35
        for event in self.gestures.press(now, point): self.request(event)
        self.grab_offset = (self.c.pet.x - point[0], self.c.pet.y - point[1])
        self.preparing_hold = True
        if self.c.pet.surface == Surface.BOTTOM and not self.c.motion.busy: self.c.pet.vx = 0

    def release(self, point, now=None):
        now = time.monotonic() if now is None else now
        self.preparing_hold = False
        for event in self.gestures.release(now, point, self.c.settings.dragging): self.request(event)

    def cancel(self):
        self.gestures.cancel()
        self.pending = None
        self.steps.clear(); self.current = None
        self.chase_origin = None
        self.preparing_hold = False
        if self.c.dragging: self.c.release()

    def sample(self, point, hit, pet_zone, now=None):
        c = self.c
        if self.blocked():
            self.cancel(); return
        now = time.monotonic() if now is None else now
        self.pointer = point
        if c.settings.interaction:
            for event in self.gestures.advance(now, point, hit, pet_zone, c.pet.size,
                                               c.settings.petting_sensitivity, c.settings.dragging):
                self.request(event)
        else:
            # Velocity is ephemeral; Ghost never accepts clicks or hover petting.
            self.gestures.advance(now, point, False, False, c.pet.size, dragging=False)
        if c.dragging:
            c.drag(point[0] + self.grab_offset[0], point[1] + self.grab_offset[1])
            return
        if self.busy or self.gestures.press_at is not None or not c.settings.cursor or not self.safe(): return
        distance = math.hypot(point[0] - c.pet.x, point[1] - (c.pet.y - c.pet.size / 2))
        radius = c.pet.size * 1.8 * c.settings.cursor_sensitivity / 100
        if distance > radius or c.pet.action == "sleep" or c.clock < self.cooldowns.get("proximity", 0): return
        self.cooldowns["proximity"] = c.clock + self.rng.uniform(8, 18) * 100 / max(10, c.settings.interaction_frequency)
        probability = c.settings.interaction_frequency / 100 * (.25 + c.personality.curiosity * .5 + self.relationship.attention * .25)
        if self.rng.random() > probability: return
        c.overlay.effect = "?"; c.effect_until = c.clock + 1.5
        toward = 1 if point[0] > c.pet.x else -1
        speed = math.hypot(*self.gestures.velocity)
        if (c.settings.chasing and speed > 30 and c.clock >= self.cooldowns.get("chase", 0)
                and self.rng.random() < c.personality.playfulness * (.4 + self.relationship.trust * .4)):
            self.chase_origin = (c.pet.x, c.pet.y)
            self.chase_until = c.clock + 2.5
            self.cooldowns["chase"] = c.clock + 30
            c.start_action("trot")
            c.request_direction(toward)
        elif self.rng.random() < .35:
            self.begin([Step("walk", .7, -toward), Step("idle", .5), Step("walk", .7, toward)])
        else:
            greeting = [Step("turn", facing=toward)] if c.pet.facing != toward else []
            self.begin(greeting + [Step("peek"), Step("walk", .7, toward), Step("idle", .4)])
        self.relationship.attention = min(1, self.relationship.attention + .2)

    def begin(self, steps):
        self.steps = deque(steps[:4], maxlen=4)
        self.current = None
        self.chase_origin = None
        self.sequence_until = self.c.clock + 10

    def request(self, event):
        c = self.c
        if event == "release":
            if c.dragging: c.release()
            return
        if self.blocked() or not c.settings.interaction: return
        if event == 'single':
            c.cognition.relocate('single-click'); return
        if event in ('double','triple','play') and hasattr(c,'cognition'):
            c.cognition.stay_until=0;c.cognition.resting=False
        if event == "hold":
            # Landing and noninterruptible stunts have priority over pickup.
            if not c.settings.dragging or not self.safe():
                self.gestures.cancel(); self.preparing_hold = False; return
            self.steps.clear(); self.current = None; self.pending = None; self.chase_origin = None
            c.drag(c.pet.x, c.pet.y)
            return
        if event == "pet":
            if not self.safe() or c.pet.action == "sleep" or self.current or self.gestures.clicks: return
            c.petting()
            self.relationship.trust = min(1, self.relationship.trust + .03)
            self.relationship.excitement = min(1, self.relationship.excitement + .08)
            self.relationship.attention = min(1, self.relationship.attention + .1)
            self.begin([Step("sit", 2.5), Step("idle", .4)])
            return
        if event not in ("single", "double", "triple", "rest", "play"): return
        if c.dragging: return
        if event in ("double", "triple") and not c.settings.click_stunts: return
        if not self.safe() and c.pet.surface != Surface.TOP:
            self.pending = (event, c.clock + 3)
            return
        if c.clock < self.cooldowns.get("click", 0): return
        self.cooldowns["click"] = c.clock + .6
        r = self.relationship
        r.annoyance = min(1, r.annoyance + (.22 if c.clock - self.last_click < 2 else 0))
        r.excitement = min(1, r.excitement + .18)
        r.attention = min(1, r.attention + .15)
        c.personality.happiness = min(1, c.personality.happiness + .025)
        self.last_click = c.clock
        if c.pet.surface == Surface.TOP:
            self.steps.clear(); self.current = None; self.pending = None
            c.start_action("fall", True); return
        if c.pet.action == "sleep":
            self.begin([Step("stretch"), Step("idle", .5)]); return
        if event == "single" and not c.settings.click_stunts:
            self.begin([Step("peek"), Step("sit", 1.5)]); return
        if event == "rest": self.begin([Step("sit", 4)]); return
        if r.annoyance > .6 and self.rng.random() < r.annoyance:
            away = -1 if self.pointer[0] > c.pet.x else 1
            self.begin([Step("sprint", .8, away), Step("idle", 1), Step("walk", .8, -away)])
        elif event in ("triple", "play"):
            self.begin([Step("sprint", 1.2), Step("jump"), Step(self.rng.choice(["backflip", "chase"])), Step("idle", .5)])
        elif event == "double":
            self.begin([Step(self.rng.choice(["backflip", "jump", "chase"])), Step("idle", .5)])
        elif c.pet.action in ("walk", "trot", "sprint"):
            self.begin([Step("jump"), Step("idle", .5)])
        else:
            choices = ["jump", "peek", "chase"] if r.excitement > .5 else ["jump", "peek", "sit"]
            chosen = self.rng.choice(choices)
            self.begin([Step(chosen, 1.5 if chosen == "sit" else None), Step("idle", .4)])

    def advance(self, dt):
        c = self.c
        self.relationship.evolve(dt)
        if c.dragging or self.preparing_hold: return
        if self.pending:
            event, expiry = self.pending
            if c.clock > expiry: self.pending = None
            elif self.safe():
                self.pending = None; self.request(event)
        if self.chase_origin:
            distance = math.dist(self.chase_origin, (c.pet.x, c.pet.y))
            if c.clock >= self.chase_until or distance >= c.pet.size * 2 or not c.settings.chasing:
                self.chase_origin = None
                if self.safe(): c.start_action("idle")
                c.behaviour.next_at = max(c.behaviour.next_at, c.clock + 3)
            elif self.safe():
                dx = self.pointer[0] - c.pet.x
                if abs(dx) > c.pet.size * .3: c.request_direction(1 if dx > 0 else -1)
            return
        if c.clock >= self.sequence_until and (self.steps or self.current):
            self.steps.clear(); self.current = None
            if self.safe(): c.start_action("idle")
            return
        if self.current:
            if not self.safe(): return
            if self.current.duration is not None and c.clock < self.step_until: return
            if self.current.duration is None and c.pet.action == self.current.action and not c.controller.finished: return
            self.current = None
        if self.steps and self.safe():
            next_step = self.steps[0]
            if next_step.facing and not c.request_direction(next_step.facing): return
            step = self.steps.popleft()
            if step.action == 'turn' and step.facing and c.motion.core.mode != 'A':
                return
            c.start_action(step.action)
            self.current = step
            self.step_until = c.clock + (step.duration or 0)
        elif not self.steps and not self.current:
            # No continuous postponement: only completed sequences need a short handoff.
            if self.sequence_until:
                c.behaviour.next_at = max(c.behaviour.next_at, c.clock + 3)
                self.sequence_until = 0
