"""Run the unmodified 0.3 locomotion through Companion.tick before integration."""
import csv,json,sys,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from PySide6.QtWidgets import QApplication
from husky_havoc.app import Companion
from husky_havoc.model import Surface
OUT=ROOT/'reports/locomotion-research'
if (OUT/'baseline-metrics.json').exists():
 raise SystemExit('Baseline already recorded; refusing to overwrite pre-change evidence. Use record_integrated_locomotion.py.')
app=QApplication([]); app.setQuitOnLastWindowClosed(False)
c=Companion(app,OUT/'baseline-settings.json',seed=42)
for timer in (c.timer,c.environment_timer,c.cursor_timer,c.desktop.timer): timer.stop()
c.desktop.controller.paused=True; c.settings.edges='bottom'
rows=[]; results=[]
for action,speed in [('walk',45),('trot',95),('sprint',220)]:
 for direction in (-1,1):
  c.interactions.cancel(); c.pet.surface=Surface.BOTTOM; c.pet.facing=direction
  c.start_action(action,True); c.action_until=c.behaviour.next_at=1e9
  left,right,_,_=c.physics.bounds(c.pet,c.area)
  c.pet.x=left+100 if direction<0 else right-100; c.pet.vx=direction*speed
  last_v=c.pet.vx; last_a=0; trace=[]
  for i in range(360):
   dt=1/60; c.last=time.perf_counter()-dt; c.tick()
   a=(c.pet.vx-last_v)/dt; jerk=(a-last_a)/dt
   row={'case':action+str(direction),'timestamp':i*dt,'position':c.pet.x,'velocity':c.pet.vx,
        'acceleration':a,'jerk':jerk,'facing':c.pet.facing,'animation':c.pet.action,
        'frame_index':c.controller.index,'boundary_distance':min(c.pet.x-left,right-c.pet.x),
        'ground_anchor':c.pet.y,'turning_phase':'collision-turn' if c.pet.action=='turn' else 'baseline',
        'frame_duration':c.controller.frame.duration,'elapsed_frame_time':dt}
   trace.append(row); rows.append(row); last_v=c.pet.vx; last_a=a
  results.append({'case':action+str(direction),'peak_acceleration':max(abs(r['acceleration']) for r in trace),
      'peak_jerk':max(abs(r['jerk']) for r in trace),'minimum_boundary_distance':min(r['boundary_distance'] for r in trace),
      'final_action':c.pet.action,'final_velocity':c.pet.vx})
c.shutdown()
with (OUT/'traces/baseline-runtime.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
(OUT/'baseline-metrics.json').write_text(json.dumps({'source':'Unmodified 0.3 Companion.tick, isolated Qt instance; simulated time, no desktop capture',
    'cases':results,'notes':['Physics sets vx to zero at collision; facing changes in the same substep.',
    'The original turn clip recovers to idle, not the previous gait.','Fixed steps prevent positional penetration of the conservative collider, but collision acceleration/jerk are impulsive.',
    'No calibrated individual-paw tracks exist. Ground anchor is not a footsliding measurement.']},indent=2))
print(json.dumps(results,indent=2))
