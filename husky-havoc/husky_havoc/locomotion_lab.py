"""Isolated deterministic simulation shared by experiments and animation-studio review."""
import math
from dataclasses import dataclass
from .animation import AnimationController
from .locomotion_baseline import BaselinePhysics
from .model import Area, Character, Surface
from .turning import TurningController, TurnParameters, Phase, SPEEDS


@dataclass(frozen=True)
class Scenario:
    index: int=0
    gait: str='trot'
    direction: int=1
    size: int=128
    width: int=640
    height: int=360
    dpi: float=1
    fps: str='60'
    context: str='boundary'
    interruption: str='none'


def scenarios():
    rows=[]
    for gait in ('walk','trot','sprint','cursor-chase','post-stunt'):
        for direction in (-1,1):
            for size in (64,128,256):
                for fps in ('30','60','144','variable'):
                    i=len(rows)
                    rows.append(Scenario(i,gait,direction,size,(640,1366,1920)[i%3],(480,768,1080)[i%3],
                        (1,1.25,1.5,2)[i%4],fps,('boundary','midfield','taskbar','window')[i%4],
                        ('none','click','network','fullscreen','support-loss')[i%5]))
    return rows


class TurnSimulation:
    def __init__(self,library,mode='G',scenario=None,parameters=None):
        self.library=library; self.mode=mode; self.scenario=scenario or Scenario()
        s=self.scenario
        self.gait=s.gait if s.gait in SPEEDS else 'trot'
        self.speed=SPEEDS[self.gait]*s.size/128
        self.pet=Character(size=s.size,facing=s.direction,action=self.gait,vx=self.speed*s.direction)
        self.area=Area(0,0,s.width,s.height)
        self.physics=BaselinePhysics(); self.turn=TurningController(mode,parameters)
        self.animation=AnimationController(library); self.animation.play(self.gait,True)
        self.animation.index=s.index%6
        self.left,self.right,_,_=self.physics.bounds(self.pet,self.area)
        distance=min((self.right-self.left)*.5,self.speed*.9+40)
        self.pet.x=self.right-distance if s.direction>0 else self.left+distance
        self.pet.y=s.height; self.intent=s.direction
        self.time=0.; self.accumulator=0.; self.frame_count=0
        self.previous_v=self.pet.vx; self.previous_a=0.; self.previous_facing=s.direction
        self.started=None; self.finished=None; self.restarts=0; self.interrupted=False
        self.samples=[]; self.frame_times=[]; self.baseline_turn=False
        self.pose_facing=None; self.hop=0.; self.pending_events=0

    def play(self,action):
        if self.animation.play(action,True): self.restarts+=1
        self.pet.action=action

    def tick(self,elapsed):
        self.frame_times.append(elapsed); self.accumulator+=min(.1,elapsed)
        while self.accumulator>=1/120:
            self.accumulator-=1/120; self.step(1/120)

    def step(self,dt):
        self.time+=dt; s=self.scenario; p=self.pet
        floor=s.height
        if s.context=='taskbar': floor-=48*(.5+.5*math.sin(self.time*5))
        if s.context=='window': floor-=s.height*.25+8*math.sin(self.time*2)
        grounded=True
        if s.gait=='post-stunt' and self.time<.20: grounded=False
        if s.interruption=='support-loss' and .5<self.time<.8: grounded=False
        if s.interruption=='fullscreen' and .5<self.time<.65:
            self.turn.cancel(); return
        if s.context=='midfield' and self.time>=.3: self.intent=-s.direction
        if self.turn.busy and s.interruption in ('click','network') and not self.interrupted:
            self.pending_events=1; self.interrupted=True  # Deferred, not injected into the physics maneuver.
        p.y=floor; self.physics.surfaces.ground=floor
        previous_action=p.action; emergency=False; penetration=0
        if self.mode=='A':
            if s.context=='midfield': p.facing=self.intent
            events=self.animation.advance(dt)
            target=SPEEDS.get(p.action,0)*s.size/128*p.facing
            wall=self.physics.step(p,self.area,dt,target)
            if 'wall' in wall:
                self.baseline_turn=True; self.started=self.started or self.time; self.play('turn')
            if self.animation.finished:
                self.play('idle'); self.finished=self.finished or self.time
            self.pose_facing=-p.facing if p.action=='turn' else p.facing
            phase='TURN' if p.action=='turn' else 'BASELINE'
            if s.context=='midfield' and p.vx*self.intent>=self.speed*.95: self.finished=self.finished or self.time
        else:
            motion=self.turn.step(p.x,p.vx,p.facing,self.speed*self.intent,self.left,self.right,s.size,dt,
                                  self.gait,self.animation.index,grounded)
            p.x,p.vx,p.facing=motion.x,motion.velocity,motion.facing
            phase=motion.phase; emergency=motion.emergency; penetration=motion.penetration; self.hop=motion.hop
            if self.turn.busy: self.started=self.started or self.time
            if self.turn.completed:
                self.finished=self.finished or self.time; self.intent=p.facing
            self.pose_facing=None
            if self.turn.phase==Phase.PLANT:
                self.play(self.gait); self.animation.index=self.turn.plant_frame if self.turn.phase_matching else self.animation.index
            elif self.turn.phase==Phase.TURN:
                self.play('jump' if self.mode=='F' else 'turn')
                self.animation.index=min(5,int(self.turn.elapsed/self.turn.p.turn*6))
                self.animation.elapsed=0; self.animation.finished=False; self.pose_facing=self.turn.origin
            else:
                if p.action in ('turn','jump'):
                    self.play(self.gait)
                    if self.turn.phase_matching: self.animation.index=self.turn.plant_frame
                self.animation.advance(dt,abs(p.vx)/max(1,self.speed))
                if self.turn.phase_matching and self.turn.phase in (Phase.DECELERATE,Phase.ACCELERATE) and abs(p.vx)<self.turn.cruise*.25:
                    self.animation.index=self.turn.plant_frame; self.animation.elapsed=0
        a=(p.vx-self.previous_v)/dt; jerk=(a-self.previous_a)/dt
        self.samples.append({'timestamp':self.time,'position':p.x,'velocity':p.vx,'acceleration':a,'jerk':jerk,
            'facing':p.facing,'animation':p.action,'frame_index':self.animation.index,
            'boundary_distance':min(p.x-self.left,self.right-p.x),'ground_anchor':p.y-self.hop,
            'ground_relative_error':abs((p.y-self.hop)-floor) if grounded else 0,
            'turning_phase':phase,'frame_duration':self.animation.frame.duration,'elapsed_frame_time':dt,
            'facing_velocity_inconsistency':int(p.vx*p.facing<-2),
            'facing_changes':int(p.facing!=self.previous_facing),'emergency':int(emergency),'penetration':penetration,
            'velocity_delta':abs(p.vx-self.previous_v),'render_facing':self.pose_facing or p.facing,
            'restarts':self.restarts,'grounded':grounded})
        self.previous_v,self.previous_a,self.previous_facing=p.vx,a,p.facing

    def run(self,limit=8):
        while self.time<limit and (self.finished is None or self.time<self.finished+.20):
            dt=(1/30,1/144,1/60,.07,1/60)[self.frame_count%5] if self.scenario.fps=='variable' else 1/int(self.scenario.fps)
            self.tick(dt); self.frame_count+=1
        return self

    def metrics(self):
        rows=self.samples
        return {'completed':int(self.finished is not None),'completion_seconds':(self.finished or self.time)-(self.started or 0),
            'peak_acceleration':max(abs(r['acceleration']) for r in rows),'peak_jerk':max(abs(r['jerk']) for r in rows),
            'velocity_discontinuity':max(r['velocity_delta'] for r in rows),
            'boundary_penetration':max(r['penetration'] for r in rows),'emergency_clamps':sum(r['emergency'] for r in rows),
            'facing_velocity_inconsistency':sum(r['facing_velocity_inconsistency'] for r in rows)/len(rows),
            'unintended_reversals':max(0,sum(r['facing_changes'] for r in rows)-1),
            'animation_restarts':self.restarts,'ground_anchor_displacement':max(r['ground_relative_error'] for r in rows),
            'frame_time_max':max(self.frame_times),'frame_time_min':min(self.frame_times),
            'foot_sliding':None}
