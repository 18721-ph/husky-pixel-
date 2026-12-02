"""Configuration-space protection, bounded visibility graph and ballistic routes."""
import math,heapq
from dataclasses import dataclass
from .desktop_environment import Rect
from .semantic_perception import Region

def footprint(x,y,size):
    # Entire source square is conservative across every approved pose.
    return Rect(x-size*.5,y-size*.907,x+size*.5,y+size*.094)

class ProtectionMap:
    def __init__(self,area,size,regions=()):
        self.area=area;self.size=size;self.regions=list(regions)[:256]
        margin=max(6,size*.06)
        self.obstacles=[Rect(r.rect.left-size*.5-margin,r.rect.top-size*.094-margin,
                             r.rect.right+size*.5+margin,r.rect.bottom+size*.907+margin) for r in self.regions]
    def valid(self,p):
        x,y=p;a=self.area;s=self.size
        return a.x+s*.5<=x<=a.x+a.width-s*.5 and a.y+s*.907<=y<=a.y+a.height and not any(r.contains(x,y) for r in self.obstacles)
    def clear_segment(self,a,b):
        # Exact rectangle segment intersection via slab clipping, no thin-obstacle sampling gaps.
        if not self.valid(a) or not self.valid(b):return False
        for r in self.obstacles:
            lo,hi=0.,1.
            for start,delta,mn,mx in ((a[0],b[0]-a[0],r.left,r.right),(a[1],b[1]-a[1],r.top,r.bottom)):
                if abs(delta)<1e-9:
                    if not mn<=start<=mx:lo,hi=1,0;break
                else:
                    u,v=sorted(((mn-start)/delta,(mx-start)/delta));lo=max(lo,u);hi=min(hi,v)
            if lo<=hi:return False
        return True
    def nearest(self,origin,avoid=()):
        a=self.area;s=self.size;step=max(24,s*.5)
        points=[]
        for y in [a.y+a.height]+[r.top-2 for r in self.obstacles]:
            for i in range(max(1,int((a.width-s)/step))+1):
                p=(min(a.x+a.width-s*.5-4,a.x+s*.5+4+i*step),y)
                if self.valid(p):points.append(p)
        for r in self.obstacles:
            for p in ((r.left-2,r.top-2),(r.right+2,r.top-2),(r.left-2,r.bottom+2),(r.right+2,r.bottom+2)):
                if self.valid(p):points.append(p)
        return min(points,key=lambda p:math.dist(origin,p)+sum(max(0,self.size*2-math.dist(p,q))*3 for q in avoid),default=None)
    def route(self,start,end):
        if not self.valid(start) or not self.valid(end):return []
        nodes=[start,end]
        for r in self.obstacles[:32]:
            nodes.extend(p for p in ((r.left-2,r.top-2),(r.right+2,r.top-2),(r.left-2,r.bottom+2),(r.right+2,r.bottom+2)) if self.valid(p))
        todo=[(math.dist(start,end),0,0)];best={0:0};prev={}
        while todo:
            _,cost,i=heapq.heappop(todo)
            if cost>best[i]:continue
            if i==1:
                path=[end]
                while i in prev:i=prev[i];path.append(nodes[i])
                return path[::-1]
            for j,p in enumerate(nodes):
                if i==j or not self.clear_segment(nodes[i],p):continue
                new=cost+math.dist(nodes[i],p)
                if new<best.get(j,float('inf')):best[j]=new;prev[j]=i;heapq.heappush(todo,(new+math.dist(p,end),new,j))
        return []

@dataclass(frozen=True)
class Move:
    kind:str
    start:tuple
    end:tuple
    duration:float
    vx:float=0
    vy:float=0
    def point(self,t):
        t=min(self.duration,max(0,t))
        if self.kind=='jump':return (self.start[0]+self.vx*t,self.start[1]+self.vy*t+500*t*t)
        u=t/max(.001,self.duration);return tuple(a+(b-a)*u for a,b in zip(self.start,self.end))

def jump(start,end,protection,max_speed=420):
    for duration in (.45,.6,.75,.9,1.05):
        vx=(end[0]-start[0])/duration;vy=(end[1]-start[1]-500*duration**2)/duration
        if abs(vx)>max_speed or not -550<=vy<=0:continue
        move=Move('jump',start,end,duration,vx,vy)
        points=[move.point(i*duration/120) for i in range(121)]
        if all(protection.valid(p) for p in points) and all(protection.clear_segment(a,b) for a,b in zip(points,points[1:])):return move
    return None

def composer_route(start,end,region,protection):
    """Only an unfocused virtual upper rim, with every whole-body trajectory checked."""
    r=region.rect;s=protection.size
    y=r.top-s*.094-max(6,s*.06)-3
    direction=1 if end[0]>start[0] else -1
    a=(r.left-s*.5-10,y);b=(r.right+s*.5+10,y)
    if direction<0:a,b=b,a
    up=jump(start,a,protection);down=jump(b,end,protection)
    if not up or not down or not protection.clear_segment(a,b):return []
    return [up,Move('walk',a,b,math.dist(a,b)/95),down]
