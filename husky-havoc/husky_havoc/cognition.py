"""Attention awareness without virtual platforms, cursor obstacles or teleportation."""
import math,time
from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor
from .windows import user32
from .desktop_environment import Rect,logical_rect
from .semantic_perception import PerceptionWorker,Region
from .navigation import ProtectionMap
from .model import Surface

class Cognition:
    def __init__(self,c):
        self.c=c;self.worker=PerceptionWorker();self.regions=[];self.status='unknown';self.foreground=0
        self.next_probe=0;self.observed_at=0;self.hidden=False
        self.route=[];self.elapsed=0;self.resting=False # Gated organization compatibility only.
        self.target_x=None;self.stay_until=0;self.follow_until=0;self.last_pointer=None;self.next_decision=0
        self.move_reason=''
        self.timer=QTimer();self.timer.timeout.connect(self.observe);self.timer.start(1000)
    @property
    def owns_position(self):return False # Physics alone owns height and support.
    @property
    def busy(self):return self.hidden or self.target_x is not None or self.c.clock<self.stay_until
    def protection(self):
        c=self.c;regions=list(self.regions) if c.settings.semantic_avoidance else []
        if c.settings.semantic_avoidance and self.foreground and (self.status!='available' or time.monotonic()-self.observed_at>20):
            rect=c.desktop.native.rect(self.foreground)
            if rect:regions=[Region(logical_rect(rect,c.desktop.native_monitor,c.desktop.screen),'uncertain-foreground',100,.2)]
        return ProtectionMap(c.area,c.pet.size,regions) # Pointer is input, never an obstacle.
    def set_obstructed(self,blocked):
        c=self.c
        if blocked and not self.hidden:
            self.cancel();c.interactions.cancel();c.desktop.controller.cancel();c.motion.cancel()
            if c.pet.surface==Surface.BOTTOM:c.start_action('idle',True)
        if self.hidden!=blocked:self.hidden=blocked;c.visibility.reconcile(False)
    def observe(self):
        c=self.c
        if c.desktop.locked or c.hidden or c.paused or c.suppressed:return
        point=QCursor.pos();self.last_pointer=(point.x(),point.y())
        if not c.settings.semantic_avoidance:
            self.regions=[];self.set_obstructed(False);return
        now=time.monotonic();fg=int(user32.GetForegroundWindow() or 0)
        if fg==int(c.overlay.winId()) or fg in c.desktop.native.shell_handles:fg=0
        self.timer.setInterval(250 if fg or self.busy else 1000)
        if fg!=self.foreground:self.foreground=fg;self.regions=[];self.status='unknown';self.next_probe=0
        result=self.worker.receive()
        if result and result[0]==fg:
            data=result[1];self.status=data['status'];self.observed_at=now
            self.regions=[Region(logical_rect(Rect(*r['rect']),c.desktop.native_monitor,c.desktop.screen),r['role'],100 if r['focused'] else 50) for r in data['regions']]
        if fg and now>=self.next_probe:self.worker.submit(fg);self.next_probe=now+15
        if not fg:self.status='available';self.regions=[];self.observed_at=now
        self.set_obstructed(any(r.contains(c.pet.x,c.pet.y) for r in self.protection().obstacles))
    def cancel(self):
        self.route.clear();self.elapsed=0;self.target_x=None;self.follow_until=0;self.resting=False
    def ground_ready(self):
        c=self.c
        return c.pet.surface==Surface.BOTTOM and c.physics.surfaces.support is None and abs(c.pet.y-c.physics.surfaces.floor(c.area))<=2
    def relocate(self,reason='menu',protection=None):
        c=self.c
        if c.hidden or c.suppressed or c.desktop.locked or not self.ground_ready():return False
        protection=protection or self.protection();start=(c.pet.x,c.pet.y)
        if not protection.valid(start):self.set_obstructed(True);return False
        left,right,_,_=c.physics.bounds(c.pet,c.area)
        distance=max(100,c.pet.size*1.5)
        candidates=[self.last_pointer[0]] if reason=='follow' and self.last_pointer else [c.pet.x+c.pet.facing*distance,c.pet.x-c.pet.facing*distance]
        candidates=[max(left,min(right,x)) for x in candidates]
        target=next((x for x in candidates if abs(x-c.pet.x)>12 and protection.clear_segment(start,(x,start[1]))),None)
        if target is None:return False
        follow=self.follow_until;self.cancel()
        if reason=='follow':self.follow_until=follow
        c.interactions.cancel();c.desktop.controller.cancel()
        self.target_x=target;self.move_reason=reason;self.stay_until=c.clock+20
        return True
    def advance(self,dt):
        c=self.c
        if c.suppressed or c.hidden or c.paused:return
        if self.target_x is not None:
            if not self.ground_ready() or not self.protection().clear_segment((c.pet.x,c.pet.y),(self.target_x,c.pet.y)):
                self.target_x=None
                if c.pet.surface==Surface.BOTTOM:c.start_action('idle',True)
                return
            dx=self.target_x-c.pet.x
            if abs(dx)<6:self.target_x=None;c.start_action('idle',True);return
            if c.request_direction(1 if dx>0 else -1) and c.pet.action!='walk':c.start_action('walk',True)
            return
        if c.clock<self.follow_until and c.clock>=self.next_decision:
            self.next_decision=c.clock+1
            if self.last_pointer and abs(c.pet.x-self.last_pointer[0])>c.pet.size*2:self.relocate('follow')
    def velocity(self,proposed):
        c=self.c
        if self.hidden:return 0
        if self.target_x is not None:proposed=math.copysign(min(abs(proposed),math.sqrt(300*abs(self.target_x-c.pet.x))),proposed)
        protection=self.protection()
        if c.pet.surface==Surface.BOTTOM and proposed and protection.regions:
            if not protection.clear_segment((c.pet.x,c.pet.y),(c.pet.x+proposed*.5,c.pet.y)):return 0
        return proposed
    def command(self,name):
        c=self.c
        if name in ('Go away','Move aside'):return self.relocate('menu')
        if name=='Hide for 30 seconds':c.visibility.temporary_hide(30);return
        if name=='Follow temporarily':self.follow_until=c.clock+10;self.next_decision=0;return
        if name=='Return to taskbar':self.cancel();self.stay_until=0;c.reset_position();return
        if name=='Perform random stunt':c.interactions.request('double');return
        if name=='Desktop parkour' or c.pet.surface!=Surface.BOTTOM:return False
        self.cancel();c.motion.cancel();c.interactions.cancel();c.desktop.controller.cancel()
        actions={'Sit':'sit','Stay':'idle','Lie down':'sleep','Stand':'idle','Stretch':'stretch','Two-legged stunt':'bipedal'}
        action=actions.get(name,'idle')
        if action in c.library.clips:c.start_action(action,True)
        self.stay_until=c.clock+(30 if name=='Stay' else 8)
    def close(self):self.timer.stop();self.worker.close()
