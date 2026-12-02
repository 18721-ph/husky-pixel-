"""Local attention-aware navigation; unknown geometry never grants permission."""
import math,time
from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor
from .windows import user32
from .desktop_environment import Rect,logical_rect
from .semantic_perception import PerceptionWorker,Region
from .navigation import ProtectionMap,Move,jump,composer_route,footprint
from .model import Surface
from .utility import Choice,choose

class Cognition:
    def __init__(self,c):
        self.c=c;self.worker=PerceptionWorker();self.regions=[];self.status='unknown';self.foreground=0
        self.next_probe=0;self.observed_at=0;self.hidden=False;self.route=[];self.elapsed=0;self.avoid=[]
        self.stay_until=0;self.follow_until=0;self.last_pointer=None;self.pointer_at=-100;self.next_decision=0
        self.move_reason='';self.clearance_started=None;self.last_clearance=None;self.next_parkour=45
        self.resting=False
        self.recent=[]
        self.route_purpose=''
        self.timer=QTimer();self.timer.timeout.connect(self.observe);self.timer.start(250)

    @property
    def owns_position(self):return bool(self.route) or self.resting
    @property
    def busy(self):return bool(self.route) or self.resting or self.c.clock<self.stay_until

    def protection(self,include_pointer=False):
        c=self.c;regions=list(self.regions)
        if self.foreground and (self.status!='available' or time.monotonic()-self.observed_at>20):
            rect=c.desktop.native.rect(self.foreground)
            if rect:regions=[Region(logical_rect(rect,c.desktop.native_monitor,c.desktop.screen),'uncertain-foreground',100,.2)]
        if include_pointer and self.last_pointer and c.clock-self.pointer_at<2:
            x,y=self.last_pointer;regions.append(Region(Rect(x-20,y-20,x+20,y+20),'recent-pointer',90))
        return ProtectionMap(c.area,c.pet.size,regions)

    def observe(self):
        c=self.c
        if c.desktop.locked or c.hidden or c.paused:return
        now=time.monotonic();fg=int(user32.GetForegroundWindow() or 0)
        if fg==int(c.overlay.winId()) or fg in c.desktop.native.shell_handles:fg=0
        self.timer.setInterval(250 if fg or self.busy else 1000)
        if self.route_purpose=='parkour' and not c.desktop.native.desktop_visible:
            self.cancel();c.pet.surface=Surface.AIR;c.pet.vy=0
        if fg!=self.foreground:
            self.foreground=fg;self.regions=[];self.status='unknown';self.next_probe=0
        result=self.worker.receive()
        if result and result[0]==fg:
            data=result[1];self.status=data['status'];self.observed_at=now
            self.regions=[Region(logical_rect(Rect(*r['rect']),c.desktop.native_monitor,c.desktop.screen),r['role'],100 if r['focused'] else 80 if r['role'] in ('Edit','Document') else 50) for r in data['regions']]
        if fg and now>=self.next_probe and not c.suppressed:
            self.worker.submit(fg);self.next_probe=now+15
        if not fg:self.status='available';self.regions=[];self.observed_at=now
        point=QCursor.pos();point=(point.x(),point.y())
        if self.last_pointer and math.dist(point,self.last_pointer)>3:self.pointer_at=c.clock
        self.last_pointer=point
        if not c.settings.semantic_avoidance:return
        protection=self.protection()
        if not protection.valid((c.pet.x,c.pet.y)) and not c.suppressed:
            self.relocate('protected-region',protection=protection)
        elif self.hidden and not self.route:
            self.hidden=False;c.visibility.reconcile(False)
        if self.route and not all(protection.valid(m.end) for m in self.route):self.relocate('changed-geometry',protection=protection)
        if not self.busy and not c.motion.busy and c.pet.action in ('walk','trot','sprint') and abs(c.pet.vx)>5:
            ahead=(c.pet.x+c.pet.vx*.5+c.pet.facing*c.pet.size*.6,c.pet.y)
            if not protection.valid(ahead):self.avoid_ahead(protection)

    def avoid_ahead(self,protection):
        c=self.c;start=(c.pet.x,c.pet.y);planned=[]
        for region in protection.regions:
            if region.role not in ('Edit','Document','ComboBox'):continue
            r=region.rect;end=(r.right+c.pet.size*.6+20 if c.pet.facing>0 else r.left-c.pet.size*.6-20,c.pet.y)
            if (end[0]-start[0])*c.pet.facing<=0:continue
            planned=composer_route(start,end,region,protection)
            if planned:break
        decision=choose([Choice('cross-above',4,effort=.6,curiosity=1,eligible=bool(planned)),
                         Choice('retreat',4,effort=.15),Choice('wait',3)],c.personality,self.recent)
        self.recent=(self.recent+[decision.name])[-6:]
        if decision.name=='cross-above':
            c.motion.cancel();c.desktop.controller.cancel();self.route=planned;self.elapsed=0
        else:c.request_direction(-c.pet.facing)

    def cancel(self):self.route=[];self.elapsed=0;self.follow_until=0;self.resting=False;self.route_purpose=''

    def relocate(self,reason='single-click',protection=None):
        c=self.c
        if c.hidden or c.suppressed or c.desktop.locked:return False
        protection=protection or self.protection();start=(c.pet.x,c.pet.y)
        if reason=='single-click':
            self.avoid.append(start);self.avoid=self.avoid[-4:];self.stay_until=c.clock+20
            protection=ProtectionMap(c.area,c.pet.size,protection.regions+[Region(Rect(start[0]-c.pet.size*.6,start[1]-c.pet.size,start[0]+c.pet.size*.6,start[1]+10),'relocation-origin',100)])
        end=protection.nearest(self.last_pointer if reason=='follow' and self.last_pointer else start,self.avoid)
        follow=self.follow_until
        self.cancel();c.motion.cancel();c.interactions.cancel();c.desktop.controller.cancel()
        if reason=='follow':self.follow_until=follow
        c.pet.vx=c.pet.vy=0;c.overlay.effect='↗';c.effect_until=c.clock+.35
        self.move_reason=reason;self.clearance_started=c.clock
        if end is None:
            self.hidden=True;c.visibility.reconcile(False);return False
        # An obstructing start cannot have a zero-overlap path. Clear the overlay first.
        travel=math.dist(start,end)/max(95,c.pet.size*2)
        if not protection.valid(start) or travel>.3:
            self.hidden=True;c.visibility.reconcile(False)
            c.pet.x,c.pet.y=end;c.pet.surface=Surface.BOTTOM
            c.physics.surfaces.support=None
            # Safe virtual resting height is owned until the next explicit movement.
            self.route=[Move('wait',end,end,.15)];self.last_clearance=0
        elif protection.clear_segment(start,end) and abs(start[1]-end[1])<1:
            self.route=[Move('walk',start,end,max(.12,travel))]
        else:
            hop=jump(start,end,protection)
            if hop:self.route=[hop]
            else:
                self.hidden=True;c.visibility.reconcile(False);c.pet.x,c.pet.y=end;self.route=[Move('wait',end,end,.15)]
        c.start_action('idle',True);return True

    def advance(self,dt):
        c=self.c
        if c.suppressed or c.hidden or c.paused:return
        if self.route:
            move=self.route[0];self.elapsed+=dt
            c.pet.x,c.pet.y=move.point(self.elapsed);c.pet.vx=c.pet.vy=0
            action={'jump':'jump','walk':'walk','rear':'bipedal','balance':'bipedal','land':'land'}.get(move.kind,'idle')
            if action not in c.library.clips:action='peek'
            if c.pet.action!=action:c.controller.play(action,True);c.pet.action=action
            if move.kind=='jump':
                c.controller.index=min(5,int(self.elapsed/move.duration*6));c.controller.elapsed=0
            if move.kind=='balance' and action=='bipedal':
                c.controller.index=8+min(3,int(self.elapsed/move.duration*4));c.controller.elapsed=0
            if move.end[0]!=move.start[0]:c.pet.facing=1 if move.end[0]>move.start[0] else -1
            c.pet.surface=Surface.BOTTOM
            if self.elapsed>=move.duration:
                c.pet.x,c.pet.y=move.end;self.route.pop(0);self.elapsed=0
                if not self.route:
                    self.resting=abs(c.pet.y-c.physics.surfaces.floor(c.area))>2
                    self.hidden=not self.protection().valid((c.pet.x,c.pet.y))
                    self.stay_until=max(self.stay_until,c.clock+5)
                    c.start_action('land' if move.kind=='jump' else 'idle',True)
                    self.last_clearance=c.clock-(self.clearance_started or c.clock)
                    c.visibility.reconcile(False)
            return
        if c.clock<self.follow_until and c.clock>=self.next_decision:
            self.next_decision=c.clock+1
            if self.last_pointer and math.dist((c.pet.x,c.pet.y),self.last_pointer)>c.pet.size*2:self.relocate('follow')
        if c.clock>=self.next_parkour and c.desktop.native.desktop_visible and not self.busy and c.interactions.safe():
            self.next_parkour=c.clock+60;self.parkour()

    def parkour(self):
        c=self.c
        if not c.settings.icon_parkour or not c.desktop.native.desktop_visible:return False
        protection=self.protection();start=(c.pet.x,c.pet.y)
        icons=c.desktop.visible_icons()
        for icon in sorted(icons,key=lambda i:math.dist(start,c.desktop.icon_point(i))):
            r=logical_rect(icon.rect,c.desktop.native_monitor,c.desktop.screen)
            other=[Region(logical_rect(i.rect,c.desktop.native_monitor,c.desktop.screen),'desktop-icon',70) for i in icons if i is not icon]
            protection=ProtectionMap(c.area,c.pet.size,self.protection().regions+other)
            end=((r.left+r.right)/2,r.top-c.pet.size*.094-8)
            up=jump(start,end,protection);down=jump(end,start,protection)
            if up and down:
                self.route=[Move('rear',start,start,1.92),up,Move('land',end,end,.25),Move('balance',end,end,.4),down];self.elapsed=0
                self.route_purpose='parkour'
                c.motion.cancel();c.desktop.controller.cancel();return True
        return False

    def command(self,name):
        c=self.c
        if name in ('Go away','Move aside'):return self.relocate('single-click')
        if name=='Hide for 30 seconds':c.visibility.temporary_hide(30);return
        if name=='Follow temporarily':self.follow_until=c.clock+10;self.next_decision=0;return
        if name=='Return to taskbar':self.cancel();self.stay_until=0;c.reset_position();return
        if name=='Perform random stunt':c.interactions.request('double');return
        if name=='Desktop parkour':self.parkour();return
        self.cancel();c.motion.cancel();c.interactions.cancel();c.desktop.controller.cancel()
        actions={'Sit':'sit','Stay':'idle','Lie down':'sleep','Stand':'idle','Stretch':'stretch','Two-legged stunt':'bipedal'}
        action=actions.get(name,'idle')
        if action in c.library.clips:c.start_action(action,True)
        self.stay_until=c.clock+(30 if name=='Stay' else 8)

    def close(self):self.timer.stop();self.worker.close()
