import random
from collections import deque
from .model import Surface


class Behaviour:
    def __init__(self, personality, seed=None):
        self.personality = personality
        self.rng = random.Random(seed)
        self.history = deque(maxlen=4)
        self.cooldowns = {}
        self.next_at = 8.0

    def weights(self, settings, surface, near_wall=False):
        p = self.personality
        activity = settings.activity / 100
        stunt = settings.stunts / 100
        if surface == Surface.AIR:
            return {}
        if surface == Surface.TOP:
            return {"fall": 1}
        if surface in (Surface.LEFT, Surface.RIGHT):
            return {}
        weights = {
            "idle": .15 + (1 - activity),
            "walk": activity * (.3 + p.curiosity),
            "trot": activity * p.energy,
            "sprint": activity * p.energy * p.mischievousness,
            "sit": .15 + (1 - p.energy),
            "sleep": p.sleepiness * 2 + (1 - activity) * .3,
            "stretch": .25 + p.sleepiness * .3,
            "yawn": p.sleepiness * .6,
            "chase": activity * p.playfulness * p.happiness,
            "jump": activity * p.curiosity * .5,
            "backflip": activity * stunt * p.playfulness * p.mischievousness,
        }
        if near_wall and settings.edges == "all":
            weights["climb"] = activity * p.energy * (3 if settings.personality == "Parkour Husky" else .7)
            weights["peek"] = p.curiosity * activity
        return weights

    def choose(self, now, settings, surface, available, near_wall=False):
        weights = self.weights(settings, surface, near_wall)
        for key in list(weights):
            if key not in available or self.cooldowns.get(key, 0) > now or (self.history and self.history[-1] == key):
                del weights[key]
            elif key in self.history:
                weights[key] *= .25
        if not weights or sum(weights.values()) <= 0:
            self.next_at = now + 2
            return None
        action = self.rng.choices(list(weights), list(weights.values()))[0]
        self.history.append(action)
        self.cooldowns[action] = now + (50 if action == "backflip" else 18)
        self.next_at = now + self.rng.uniform(8, 45)
        if action == "sleep":
            self.next_at += self.rng.uniform(20, 60)
        return action
