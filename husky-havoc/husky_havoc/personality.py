from dataclasses import dataclass

PRESETS = {
    "Chill Husky": (.35, .45, .25, .65, .45, .2),
    "Playful Husky": (.8, .9, .9, .85, .15, .6),
    "Chaotic Husky": (.9, .75, .95, .8, .1, .95),
    "Sleepy Husky": (.2, .25, .2, .6, .9, .1),
    "Parkour Husky": (.95, .85, .75, .8, .1, .8),
}


@dataclass
class Personality:
    energy: float
    curiosity: float
    playfulness: float
    happiness: float
    sleepiness: float
    mischievousness: float

    @classmethod
    def preset(cls, name):
        return cls(*PRESETS[name])

    def evolve(self, dt, resting):
        self.energy = max(.05, min(1, self.energy + dt * (.003 if resting else -.001)))
        self.sleepiness = max(0, min(1, self.sleepiness + dt * (-.003 if resting else .0008)))
        self.happiness += (.65 - self.happiness) * min(dt * .001, 1)
        self.curiosity += (.6 - self.curiosity) * min(dt * .0005, 1)
        self.playfulness += (.6 - self.playfulness) * min(dt * .0005, 1)
        self.mischievousness += (.5 - self.mischievousness) * min(dt * .0003, 1)

    def pet(self):
        self.happiness = min(1, self.happiness + .12)
        self.playfulness = min(1, self.playfulness + .04)
