"""Low-priority environment sequences, independently bounded and cancellable."""
import math
import random
from collections import deque
from dataclasses import dataclass
from .model import Surface


@dataclass
class Stage:
    action: str = 'peek'
    seconds: float = 1.5
    target: tuple | None = None
    prop: str = ''


class EnvironmentBehaviorController:
    def __init__(self, companion, service, seed=None):
        self.c, self.service = companion, service
        self.rng = random.Random(seed)
        self.steps = deque(maxlen=12)
        self.current = None
        self.deadline = self.until = 0
        self.kind = ''
        self.targets = []
        self.next_mischief = 45
        self.next_window = 35
        self.travel = False
        self.carrying = False
        self.paused = False

    @property
    def busy(self): return bool(self.current or self.steps)

    @property
    def position_owned(self): return self.travel

    def cancel(self):
        was_travel = self.position_owned
        self.steps.clear(); self.current = None; self.travel = self.carrying = False
        self.service.prop.hide(); self.targets = []; self.kind = ''
        if was_travel and self.c.pet.y < self.c.physics.surfaces.floor(self.c.area)-1:
            self.c.start_action('fall', True)
        elif was_travel: self.c.physics.rescue(self.c.pet, self.c.area)

    def begin(self, stages, kind, targets=()):
        floor=self.c.physics.surfaces.floor(self.c.area)
        if any(stage.target and (abs(stage.target[1]-floor)>2 or self.c.physics.surfaces.support is not None) for stage in stages):
            self.cancel();return
        self.steps = deque(stages[:12], maxlen=12); self.current = None
        self.deadline = self.c.clock + 50
        self.kind, self.targets = kind, list(targets)
        if kind == 'mischief': self.service.next_icons = 0

    def safe(self):
        return self.c.interactions.safe() and not self.c.interactions.busy and not self.c.interactions.pending

    def event(self, name):
        c = self.c
        if name == 'time-period':
            self.begin([Stage('yawn' if self.service.day_period in (0,3) else 'stretch',2)], 'event')
        elif name in ('network-restored','charger-connected','unlock','user-return'):
            self.begin([Stage('jump',0), Stage('peek')], 'event')
        elif name == 'battery-full': self.begin([Stage('sprint',1.3), Stage('jump',0)], 'event')
        else:
            target_kind = 'network' if name == 'network-lost' else ('battery' if name.startswith('battery-') else None)
            target = self.service.notification_target(target_kind) if target_kind else None
            stages = []
            # Walk along the safe ground toward a known notification area; never open the tray.
            if target: stages.append(Stage('walk', target=(target, self.c.physics.surfaces.floor(c.area))))
            stages += [Stage('peek'), Stage('expressions' if 'network' in name else 'sit', 2)]
            if name.startswith('battery-'): stages.append(Stage('sleep', 4))
            self.begin(stages, 'event')

    def mischief(self):
        c, s = self.c, self.service
        floor=c.physics.surfaces.floor(c.area)
        visible = [i for i in s.visible_icons() if abs(s.icon_point(i)[1]-floor)<=2]
        shortcuts = [i for i in visible if not i.recycle]
        bins = [i for i in visible if i.recycle]
        if not shortcuts: return
        icon = self.rng.choice(shortcuts)
        point = s.icon_point(icon)
        targets = [icon]
        stages = [Stage('walk', target=point), Stage('peek',2)]
        can_carry = c.settings.virtual_icon_carrying and icon.image and s.prop.set_icon(icon.image, max(20,round(c.pet.size*.24)))
        if can_carry:
            destination = self.rng.choice(bins) if bins and c.settings.recycle_bin_comedy else self.rng.choice(visible)
            targets.append(destination)
            stages += [Stage('peek',1,prop='attach'), Stage('trot',target=s.icon_point(destination)),
                       Stage('sit',1,prop='drop'), Stage('chase',2)]
        else:
            # A short loop and a pawing substitute use approved frames only.
            x,y=point
            stages += [Stage('walk', target=(x+35,y)),Stage('peek',1),Stage('walk',target=(x-25,y)),Stage('chase',2)]
        stages += [Stage('walk',target=(point[0],c.physics.surfaces.floor(c.area))),Stage('idle',1)]
        self.begin(stages, 'mischief', targets)

    def explore(self):
        c = self.c
        if c.physics.surfaces.support is not None:
            neighbors=[p for p in c.physics.surfaces.platforms if p.key!=c.physics.surfaces.support
                       and abs(p.y-c.pet.y)<40 and min(abs(p.left-c.pet.x),abs(p.right-c.pet.x))<55]
            if neighbors:
                target=min(neighbors,key=lambda p:min(abs(p.left-c.pet.x),abs(p.right-c.pet.x)))
                c.request_direction(1 if (target.left+target.right)/2>c.pet.x else -1)
                self.begin([Stage('sit',1),Stage('jump',0),Stage('sit',2)],'window'); return
            # Return naturally by walking off the edge; never reposition a window.
            c.request_direction(self.rng.choice([-1,1]))
            self.begin([Stage('walk',3)], 'window'); return
        candidates = [p for p in c.physics.surfaces.platforms if 8 < c.pet.y-p.y < 65 and p.left+20 < c.pet.x < p.right-20]
        if candidates:
            self.begin([Stage('jump',0),Stage('walk',1.5),Stage('sit',2)], 'window')

    def advance(self, dt):
        c,s = self.c,self.service
        blocked = self.paused or c.paused or c.hidden or c.suppressed or s.locked
        if blocked or c.interactions.busy or c.interactions.pending or c.interactions.gestures.press_at is not None:
            if self.busy: self.cancel()
            return
        if self.kind == 'mischief' and (not c.settings.desktop_mischief or not s.targets_valid(self.targets)):
            self.cancel(); return
        if self.busy and c.clock > self.deadline: self.cancel(); return
        if self.current:
            stage = self.current
            if stage.target:
                if abs(stage.target[1]-c.physics.surfaces.floor(c.area))>2 or c.physics.surfaces.support is not None:
                    self.cancel();return
                if c.pet.surface != Surface.BOTTOM: return
                self.travel = True
                x,y = stage.target
                left,right,top,bottom = c.physics.bounds(c.pet,c.area)
                x,y=max(left,min(right,x)),max(top,min(bottom,y))
                dx,dy=x-c.pet.x,y-c.pet.y; distance=math.hypot(dx,dy)
                speed=100 if stage.action == 'trot' else 70
                if distance > 2:
                    if c.motion.busy: return
                    if abs(dx)>2 and not c.request_direction(1 if dx>0 else -1): return
                    if c.pet.action != stage.action: c.start_action(stage.action)
                    step=min(distance,speed*dt)
                    c.pet.x+=dx/distance*step
                    c.pet.vx=c.pet.vy=0
                    if self.carrying: s.prop.follow(c.pet)
                    return
                self.current=None; self.travel=False
            elif c.clock < self.until or not self.safe(): return
            elif stage.seconds == 0 and c.pet.action == stage.action and not c.controller.finished: return
            else: self.current=None
        if self.steps and self.safe():
            stage=self.steps.popleft(); self.current=stage; self.until=c.clock+stage.seconds
            self.travel=bool(stage.target)
            if stage.prop == 'attach': self.carrying=True; s.prop.follow(c.pet)
            elif stage.prop == 'drop': self.carrying=False; s.prop.hide()
            c.start_action(stage.action)
            return
        if self.busy: return
        self.travel=False; self.kind=''; self.targets=[]
        if not self.safe(): return
        event=s.inbox.pop(c.clock)
        if event: self.event(event); return
        if s.power.critical and c.settings.battery_guardian:
            if c.pet.action not in ('sleep','sit'): c.start_action('sit')
            c.behaviour.next_at=max(c.behaviour.next_at,c.clock+10); return
        frequency=c.settings.environment_frequency
        if frequency == 0: return
        if c.clock>=self.next_mischief:
            self.next_mischief=c.clock+self.rng.uniform(90,180)*50/frequency
            if c.settings.desktop_mischief and s.native.desktop_visible: self.mischief()
        if not self.busy and c.clock>=self.next_window:
            self.next_window=c.clock+self.rng.uniform(45,90)*50/frequency
            if c.settings.window_exploration: self.explore()
