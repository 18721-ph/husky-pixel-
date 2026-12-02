"""Deterministic spatial/transport experiments; synthetic geometry only."""
import sys,json,csv,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from husky_havoc.model import Area
from husky_havoc.desktop_environment import Rect
from husky_havoc.semantic_perception import Region
from husky_havoc.navigation import ProtectionMap,composer_route,footprint
from husky_havoc.transport import Transport,METHODS
from husky_havoc.animation import Library
from husky_havoc.locomotion_lab import TurnSimulation,scenarios
OUT=ROOT/'reports/cognitive-desktop-upgrade';rows=[];trajectories={}
for size in (64,96,128):
 for direction in (-1,1):
  for fps in (30,60,144,'variable'):
   for height in (40,60,80,100,120):
    region=Region(Rect(400,700-height,600,700),'Edit',100)
    protection=ProtectionMap(Area(0,0,1000,700),size,[region])
    start=(400-size*.5-25,700);end=(600+size*.5+25,700)
    if direction<0:start,end=end,start
    for mode in ('linear-control','visibility-graph','ballistic-surface'):
     begin=time.process_time();samples=[];hidden=False
     if mode=='linear-control':
      duration=abs(end[0]-start[0])/95
      samples=[(i/120,(start[0]+(end[0]-start[0])*i/max(1,round(duration*120)),700),'walk') for i in range(round(duration*120)+1)]
     elif mode=='visibility-graph':
      route=protection.route(start,end);elapsed=0
      for a,b in zip(route,route[1:]):
       import math
       duration=math.dist(a,b)/95
       samples.extend((elapsed+i/120,(a[0]+(b[0]-a[0])*i/max(1,round(duration*120)),a[1]+(b[1]-a[1])*i/max(1,round(duration*120))),'geometric-only') for i in range(round(duration*120)+1));elapsed+=duration
      hidden=not route
     else:
      moves=composer_route(start,end,region,protection);elapsed=0
      for move in moves:
       samples.extend((elapsed+i/120,move.point(i/120),move.kind) for i in range(round(move.duration*120)+1));elapsed+=move.duration
      hidden=not moves
     overlap=sum(footprint(*p,size).overlaps(region.rect) for _,p,_ in samples)/120
     rows.append({'mode':mode,'size':size,'direction':direction,'fps_label':fps,'obstacle_height':height,'protected_overlap_seconds':overlap,
       'duration':samples[-1][0] if samples else 0,'visible_route':bool(samples),'safe_suppression_required':hidden,'cpu_seconds':time.process_time()-begin})
     if size==128 and direction==1 and fps==60 and height==80:trajectories[mode]=samples
with (OUT/'experiments/navigation.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def stats(v):
 v=sorted(v);return {'median':statistics.median(v),'p95':v[round((len(v)-1)*.95)],'max':max(v)}
summary={m:{'runs':sum(r['mode']==m for r in rows),'visible_routes':sum(r['mode']==m and r['visible_route'] for r in rows),
 'overlap_seconds':stats([r['protected_overlap_seconds'] for r in rows if r['mode']==m]),'duration_seconds':stats([r['duration'] for r in rows if r['mode']==m])} for m in ('linear-control','visibility-graph','ballistic-surface')}
summary['limitations']='fps labels are coverage labels; trajectory collision validation samples at 120 Hz. Visibility-graph paths are geometric, not physically executable walks through air. Ballistic infeasibility suppresses the overlay, not an invented successful jump.'
(OUT/'protected-region-results.json').write_text(json.dumps(summary,indent=2))
(OUT/'experiments/navigation-traces.json').write_text(json.dumps(trajectories))
library=Library(ROOT/'assets/manifest.json');turns=[]
for mode in 'ABCDEFG':
 for scenario in scenarios():turns.append({'candidate':mode,'scenario':scenario.index,**TurnSimulation(library,mode,scenario).run().metrics()})
with (OUT/'experiments/turning.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=turns[0]);w.writeheader();w.writerows(turns)
transports=[]
for method in METHODS:
 for size in (64,128,256):
  for direction in (-1,1):
   move=Transport((200,300),(200+direction*100,300),size,method)
   end=move.pose(move.duration)
   transports.append({'method':method,'size':size,'direction':direction,'duration':move.duration,'placement_error':abs(end.prop[0]-(200+direction*100))+abs(end.prop[1]-300)})
(OUT/'experiments/transport.json').write_text(json.dumps(transports,indent=2));print(json.dumps(summary,indent=2))
