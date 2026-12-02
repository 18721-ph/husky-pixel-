"""Reproducible prop choreography; only final verified placement mutates the Shell."""
import math
from dataclasses import dataclass
METHODS=('MOUTH_DRAG','HIND_LEG_PUSH','HEAD_PUSH','GRAVITY_DROP','PAW_ROLL','UPRIGHT_CARRY','HEAVY_DRAG','PRECISION_PLACE')

@dataclass(frozen=True)
class TransportPose:
    pet:tuple
    prop:tuple
    action:str
    facing:int
    phase:str

class Transport:
    def __init__(self,start,end,size=128,method='MOUTH_DRAG'):
        if method not in METHODS:raise ValueError('Unknown transport')
        self.start=start;self.end=end;self.size=size;self.method=method
        self.duration=max(1.5,math.dist(start,end)/(45 if method=='HEAVY_DRAG' else 95))+1.2
    def pose(self,t):
        u=max(0,min(1,(t-.5)/(self.duration-1)));ease=u*u*(3-2*u)
        x=self.start[0]+(self.end[0]-self.start[0])*ease;y=self.start[1]+(self.end[1]-self.start[1])*ease
        facing=1 if self.end[0]>=self.start[0] else -1;s=self.size
        phase='anticipate' if t<.5 else 'inspect' if t>self.duration-.5 else 'transport'
        action='peek' if phase!='transport' else 'walk'
        px,py=x-facing*s*.31,y+s*.55
        if self.method=='HIND_LEG_PUSH':facing=-facing;px=x+facing*s*.31;action='stretch' if phase!='transport' else 'walk'
        elif self.method=='HEAD_PUSH':py=y+s*.48
        elif self.method=='PAW_ROLL':py=y+s*.16;px=x-facing*s*.28
        elif self.method=='UPRIGHT_CARRY':action='bipedal';px=x-facing*s*.15;py=y+s*.52
        elif self.method=='HEAVY_DRAG':py+=math.sin(u*math.pi*10)*s*.015
        elif self.method=='GRAVITY_DROP':
            # A short release under gravity; settle exactly at the requested destination.
            remaining=max(0,min(.4,self.duration-.5-t));y-=min(s*.35,500*remaining*remaining)
        elif self.method=='PRECISION_PLACE':
            if u>.85:x+=math.sin((u-.85)/.15*math.pi*2)*(1-u)*s*.05
        return TransportPose((px,py),(x,y),action,facing,phase)
