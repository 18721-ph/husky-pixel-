import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Frame:
    path: str
    duration: float
    anchor: tuple
    bounds: tuple
    events: tuple = ()


@dataclass(frozen=True)
class Clip:
    name: str
    frames: tuple
    loop: bool
    interruptible: bool
    recovery: str
    transitions: tuple


class Library:
    def __init__(self, manifest: Path):
        self.root = manifest.parent
        data = json.loads(manifest.read_text(encoding="utf-8"))
        self.clips = {}
        for name, item in data["animations"].items():
            frames = []
            for f in item["frames"]:
                path = (self.root / f["path"]).resolve()
                if not path.is_relative_to(self.root.resolve()) or not path.is_file():
                    raise ValueError(f"Invalid frame path: {path}")
                duration = float(f["duration_ms"]) / 1000
                if duration <= 0:
                    raise ValueError("Frame duration must be positive")
                frames.append(Frame(f["path"], duration, tuple(f["anchor"]),
                                    tuple(f["bounds"]), tuple(f.get("events", []))))
            if not frames:
                raise ValueError(f"Empty animation: {name}")
            self.clips[name] = Clip(name, tuple(frames), item["loop"],
                                    item["interruptible"], item["recovery"], tuple(item["transitions"]))
        for clip in self.clips.values():
            if clip.recovery not in self.clips:
                raise ValueError(f"Unknown recovery for {clip.name}")


class AnimationController:
    def __init__(self, library: Library):
        self.library = library
        self.clip = library.clips["idle"]
        self.index = 0
        self.elapsed = 0.0
        self.finished = False

    @property
    def frame(self):
        return self.clip.frames[self.index]

    def play(self, name, force=False):
        if name == self.clip.name and not self.finished:
            return False
        if not force and not self.clip.interruptible and not self.finished:
            return False
        self.clip = self.library.clips[name]
        self.index, self.elapsed, self.finished = 0, 0.0, False
        return True

    def advance(self, dt, speed=1.0):
        events = []
        if self.finished:
            return events
        self.elapsed += max(0, min(dt, .25)) * speed
        while self.elapsed + 1e-9 >= self.frame.duration:
            self.elapsed = max(0.0, self.elapsed - self.frame.duration)
            self.index += 1
            if self.index == len(self.clip.frames):
                if self.clip.loop:
                    self.index = 0
                else:
                    self.index -= 1
                    self.finished = True
                    events.append("finished")
                    break
            events.extend(self.frame.events)
        return events
