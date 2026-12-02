"""Small deterministic utility layer; hard eligibility gates precede personality."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Choice:
    name:str
    priority:int
    interference:float=0
    effort:float=0
    curiosity:float=0
    eligible:bool=True
def choose(choices,personality,recent=()):
    def score(c):return c.priority*1000-c.interference*10000-c.effort*(1-personality.energy)*30+c.curiosity*personality.curiosity*10-recent.count(c.name)*8
    return max((c for c in choices if c.eligible),key=score,default=None)
