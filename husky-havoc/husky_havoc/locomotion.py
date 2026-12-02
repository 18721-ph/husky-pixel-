"""Bridge turning arbitration to the existing animation, physics and behaviors."""
import csv
from .turning import TurningController, Phase, SPEEDS
from .model import Surface


class Locomotion:
    def __init__(self,c,mode='G'):
        self.c=c; self.core=TurningController(mode)
        self.resume_action='idle'; self.pose_facing=None
        self.trace=None; self.writer=None; self.last_v=0.; self.last_a=0.

    @property
    def busy(self):
        return self.core.mode!='A' and (self.core.busy or self.core.requested not in (None,self.c.pet.facing))

    def bounds(self):
        c=self.c; left,right,_,_=c.physics.bounds(c.pet,c.area)
        support=c.physics.surfaces.support
        platform=next((p for p in c.physics.surfaces.platforms if p.key==support),None)
        if platform:
            left=max(left,platform.left+c.pet.half_width*.15)
            right=min(right,platform.right-c.pet.half_width*.15)
        return left,right

    def request(self,direction):
        c=self.c
        if self.core.mode=='A' or c.pet.surface!=Surface.BOTTOM:
            c.pet.facing=direction; return True
        if direction==c.pet.facing and not self.busy: return True
        left,right=self.bounds(); distance=right-c.pet.x if direction>0 else c.pet.x-left
        if distance<self.core.stopping_distance(abs(c.pet.vx),c.pet.size): return False
        self.core.request(direction)
        return not self.busy

    def cancel(self):
        self.core.cancel(); self.pose_facing=None; self.c.overlay.pose_facing=None

    def animation_events(self,dt):
        c=self.c
        if self.core.mode!='A' and self.core.owns_pose: return []
        rate=c.settings.speed
        if self.core.mode!='A' and c.pet.action in ('walk','trot','sprint') and not c.desktop.controller.position_owned:
            nominal=abs(SPEEDS[c.pet.action])*c.pet.size/128
            rate=min(2,abs(c.pet.vx)/max(1,nominal))
        return c.controller.advance(dt,rate)

    def pose(self,action,index=None):
        c=self.c
        c.controller.play(action,True); c.pet.action=action
        if index is not None:
            c.controller.index=index; c.controller.elapsed=0; c.controller.finished=False

    def step(self,dt,target,position_owned=False):
        c=self.c; core=self.core
        if core.mode=='A': return False
        if c.physics.surfaces.support is not None and not position_owned:
            c.physics.surfaces.follow(c.pet,c.area)
        eligible=c.pet.surface==Surface.BOTTOM and not c.dragging
        if not eligible:
            self.cancel(); return False
        if not (self.busy or c.pet.action in ('walk','trot','sprint')): return False
        if position_owned and not self.busy: return False
        before=core.phase
        if not core.busy:
            self.resume_action=c.pet.action if c.pet.action in ('walk','trot','sprint') and not position_owned else 'idle'
        left,right=self.bounds()
        result=core.step(c.pet.x,c.pet.vx,c.pet.facing,target,left,right,c.pet.size,dt,
                         self.resume_action,c.controller.index)
        c.pet.x,c.pet.vx,c.pet.facing=result.x,result.velocity,result.facing
        self.pose_facing=None
        if core.phase==Phase.PLANT:
            if self.resume_action in ('walk','trot','sprint'): self.pose(self.resume_action,core.plant_frame)
            else: self.pose('idle',0)
        elif core.phase==Phase.TURN:
            self.pose('turn',min(5,int(core.elapsed/core.p.turn*6)))
            self.pose_facing=core.origin
        elif before in (Phase.PLANT,Phase.TURN):
            self.pose(self.resume_action,core.plant_frame if self.resume_action in ('walk','trot','sprint') else 0)
        elif core.phase_matching and core.phase in (Phase.DECELERATE,Phase.ACCELERATE) and abs(c.pet.vx)<core.cruise*.25:
            if self.resume_action in ('walk','trot','sprint'): self.pose(self.resume_action,core.plant_frame)
        c.overlay.pose_facing=self.pose_facing
        if core.completed:
            c.action_until=max(c.action_until,c.clock+2)
            c.behaviour.next_at=max(c.behaviour.next_at,c.clock+.75)
            if core.boundary_turn and c.settings.roaming and len(c.monitors.names())>1:
                names=c.monitors.names(); current=c.monitors.screen(c.settings.monitor).name()
                c.settings.monitor=names[(names.index(current)+1)%len(names)]
                c.area=c.monitors.area(c.settings.monitor)
                c.physics.surfaces.support=None; c.physics.surfaces.previous_support=None
                c.physics.surfaces.ground=None
                c.pet.x=c.area.x+c.pet.size; c.pet.facing=1; c.pet.vx=abs(c.pet.vx)
                c.physics.rescue(c.pet,c.area)
        if self.trace:
            a=(c.pet.vx-self.last_v)/dt; jerk=(a-self.last_a)/dt
            row={'timestamp':c.clock,'position':c.pet.x,'velocity':c.pet.vx,'acceleration':a,'jerk':jerk,
                 'facing':c.pet.facing,'animation':c.pet.action,'frame_index':c.controller.index,
                 'boundary_distance':min(c.pet.x-left,right-c.pet.x),'ground_anchor':c.pet.y,
                 'turning_phase':core.phase.value,'frame_duration':c.controller.frame.duration,'elapsed_frame_time':dt}
            if self.writer is None: self.writer=csv.DictWriter(self.trace,fieldnames=row); self.writer.writeheader()
            self.writer.writerow(row); self.last_v,self.last_a=c.pet.vx,a
        return True

    def enable_trace(self,path):
        self.trace=open(path,'w',newline='',encoding='utf-8')
        self.last_v=self.c.pet.vx

    def close(self):
        if self.trace: self.trace.close(); self.trace=None
