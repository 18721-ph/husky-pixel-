"""Deterministic 1D turning experiments. Positions are surface-relative logical pixels.

No sprites or manifest timing are changed. Profiles bound acceleration/jerk in normal
feasible turns; emergency recovery is explicitly counted instead of hidden in metrics.
"""
from dataclasses import dataclass
from enum import Enum
import math


class Phase(str, Enum):
    APPROACH='APPROACH'
    ANTICIPATE='ANTICIPATE'
    DECELERATE='DECELERATE'
    PLANT='PLANT'
    TURN='TURN'
    ACCELERATE='ACCELERATE'
    RESUME='RESUME'
    RECOVER='RECOVER'


MODES={'A':'Original collision control','B':'Stop / pivot / accelerate',
       'C':'Predictive arrival','D':'S-curve','E':'Gait-phase arrival',
       'F':'Playful hop-turn','G':'Predictive phase-aware hybrid'}
CONTACT_FRAMES={'walk':(0,3),'trot':(3,5),'sprint':(0,5),'idle':(0,)}
SPEEDS={'walk':45,'trot':95,'sprint':220,'jump':65,'backflip':-45}


@dataclass(frozen=True)
class TurnParameters:
    brake: float=.55
    turn: float=.30
    departure: float=.55
    margin: float=.04
    phase_tolerance: int=2
    anticipation: float=.05
    max_acceleration: float=1600
    max_jerk: float=24000


@dataclass(frozen=True)
class Motion:
    x: float
    velocity: float
    facing: int
    phase: str
    emergency: bool=False
    hop: float=0
    penetration: float=0


def sign(x): return 1 if x>=0 else -1


def curve(u):
    u=max(0,min(1,u))
    return u*u*u*(10+u*(-15+6*u))


def integral(u):
    u=max(0,min(1,u))
    return 2.5*u**4-3*u**5+u**6


class TurningController:
    def __init__(self,mode='G',parameters=None):
        self.mode=mode; self.p=parameters or TurnParameters()
        self.phase=Phase.APPROACH; self.elapsed=0.; self.origin=1; self.destination=-1
        self.v0=0.; self.cruise=0.; self.duration=0.; self.requested=None
        self.turns=self.emergencies=0; self.completed=False
        self.plant_frame=0; self.gait='walk'; self.cooldown=0.; self.hop=0.
        self.boundary_turn=False

    @property
    def busy(self): return self.phase not in (Phase.APPROACH,Phase.RESUME)

    @property
    def owns_pose(self): return self.phase in (Phase.PLANT,Phase.TURN)

    @property
    def phase_matching(self): return self.mode in ('E','G')

    @property
    def smooth(self): return self.mode in ('D','G')

    def request(self,direction):
        if direction not in (-1,1): return
        # A turn is committed once; repeated cursor samples cannot restart it.
        if not self.busy: self.requested=direction

    def cancel(self):
        self.phase=Phase.APPROACH; self.elapsed=0; self.requested=None; self.hop=0

    def braking_time(self,speed,size):
        scale=max(.5,size/128)
        duration=self.p.brake*(.75+.25*math.sqrt(max(1,speed)/95))
        if self.smooth:
            duration=max(duration,1.875*speed/(self.p.max_acceleration*scale),
                         math.sqrt(5.774*speed/(self.p.max_jerk*scale)))
        return duration

    def stopping_distance(self,speed,size):
        duration=self.braking_time(speed,size)
        acceleration=max(1,speed/max(duration,.001))
        classical=speed*speed/(2*acceleration)
        anticipation=self.p.anticipation if self.mode=='G' else 0
        return classical+speed*(anticipation+.10)+size*.86*self.p.margin

    def begin(self,velocity,facing,speed,direction,gait,frame,size):
        self.origin=facing; self.destination=direction; self.v0=velocity
        self.cruise=abs(speed); self.duration=self.braking_time(abs(velocity),size)
        self.gait=gait; self.elapsed=0.; self.turns+=1
        contacts=CONTACT_FRAMES.get(gait,(0,))
        candidates=[i for i in contacts if (i-frame)%6<=self.p.phase_tolerance]
        self.plant_frame=min(candidates,key=lambda i:(i-frame)%6) if candidates else 0
        self.phase=Phase.ANTICIPATE if self.mode=='G' and abs(velocity)>1 else Phase.DECELERATE
        if abs(velocity)<.1: self.phase=Phase.PLANT
        self.requested=None

    def step(self,x,velocity,facing,desired,left,right,size,dt,gait='walk',frame=0,grounded=True):
        dt=max(0,min(dt,1/30)); self.completed=False; self.hop=0
        if not grounded:
            self.cancel(); return Motion(x,velocity,facing,self.phase.value)
        self.cooldown=max(0,self.cooldown-dt)
        if self.mode=='A':
            change=max(-600*dt,min(600*dt,desired-velocity)); velocity+=change; x+=velocity*dt
            if x<=left or x>=right:
                x=max(left,min(right,x))
                if velocity: facing=1 if x<=left else -1; velocity=0; self.turns+=1; self.completed=True
            return Motion(x,velocity,facing,'BASELINE')
        if self.phase==Phase.RESUME: self.phase=Phase.APPROACH
        direction=self.requested if self.requested is not None else (sign(desired) if abs(desired)>1 else facing)
        if not self.busy:
            distance=right-x if velocity>0 or (abs(velocity)<.1 and direction>0) else x-left
            threshold=size*.86*self.p.margin if self.mode=='B' else self.stopping_distance(abs(velocity),size)
            needs_boundary=abs(desired)>1 and distance<=threshold and self.cooldown==0
            if needs_boundary or direction!=facing:
                self.boundary_turn=needs_boundary
                self.begin(velocity,facing,max(abs(desired),abs(velocity)), -facing if needs_boundary else direction,gait,frame,size)
        previous=self.elapsed; self.elapsed+=dt
        if self.phase==Phase.APPROACH:
            # Ordinary speed changes remain acceleration-limited; the experimental
            # smooth profiles apply to the turning maneuver rather than all behavior.
            velocity+=max(-600*dt,min(600*dt,desired-velocity)); x+=velocity*dt
        elif self.phase==Phase.ANTICIPATE:
            x+=velocity*dt
            if self.elapsed>=self.p.anticipation:
                self.phase=Phase.DECELERATE; self.elapsed=0
        elif self.phase==Phase.DECELERATE:
            t=max(.001,self.duration); u0=min(1,previous/t); u=min(1,self.elapsed/t)
            if self.smooth:
                x+=self.v0*t*((u-integral(u))-(u0-integral(u0))); velocity=self.v0*(1-curve(u))
            else:
                x+=self.v0*t*((u-.5*u*u)-(u0-.5*u0*u0)); velocity=self.v0*(1-u)
            if u>=1:
                velocity=0.; self.phase=Phase.PLANT; self.elapsed=0
        elif self.phase==Phase.PLANT:
            velocity=0
            if self.elapsed>=(.05 if self.phase_matching else 0): self.phase=Phase.TURN; self.elapsed=0
        elif self.phase==Phase.TURN:
            velocity=0; progress=min(1,self.elapsed/max(.12,self.p.turn))
            if progress>=.5: facing=self.destination
            if self.mode=='F': self.hop=math.sin(math.pi*progress)*size*.25
            if progress>=1:
                facing=self.destination; self.phase=Phase.ACCELERATE; self.elapsed=0
                self.duration=max(self.p.departure,1.875*self.cruise/(self.p.max_acceleration*max(.5,size/128)),
                                  math.sqrt(5.774*self.cruise/(self.p.max_jerk*max(.5,size/128)))) if self.smooth else self.p.departure
        elif self.phase==Phase.ACCELERATE:
            t=max(.001,self.duration); u0=min(1,previous/t); u=min(1,self.elapsed/t)
            target=self.cruise*self.destination
            if self.smooth:
                x+=target*t*(integral(u)-integral(u0)); velocity=target*curve(u)
            else:
                x+=target*t*.5*(u*u-u0*u0); velocity=target*u
            facing=self.destination
            if u>=1:
                self.phase=Phase.RESUME; self.elapsed=0; self.cooldown=.15; self.completed=True
        penetration=max(0,left-x,x-right)
        emergency=penetration>1e-6
        if emergency:
            x=max(left,min(right,x)); velocity=0; self.emergencies+=1
            # Constraints can become infeasible after a monitor/window moves.
            # Stop immediately for safety, then pivot once; do not hide this impulse.
            self.v0=0; self.phase=Phase.PLANT; self.elapsed=0
            self.destination=1 if x<=left else -1
        return Motion(x,velocity,facing,self.phase.value,emergency,self.hop,penetration)
