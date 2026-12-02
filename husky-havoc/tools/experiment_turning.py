import csv,json,sys,time,statistics,itertools
import psutil
from dataclasses import asdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from husky_havoc.animation import Library
from husky_havoc.turning import MODES,TurnParameters
from husky_havoc.locomotion_lab import TurnSimulation,scenarios,Scenario
OUT=ROOT/'reports/locomotion-research'
library=Library(ROOT/'assets/manifest.json')

def percentile(values,q):
    v=sorted(values); return v[min(len(v)-1,round((len(v)-1)*q))]

def aggregate(rows):
    result={}
    for key in rows[0]:
        if key=='foot_sliding': result[key]='Not quantitatively calibrated; visual/approximate only'; continue
        values=[r[key] for r in rows]
        result[key]={'median':statistics.median(values),'p95':percentile(values,.95),'max':max(values)}
    result['successful_runs']=sum(r['completed'] for r in rows)
    result['valid_runs']=sum(r['completed'] and r['boundary_penetration']<=.5 and r['unintended_reversals']==0 and r['ground_anchor_displacement']<=.5 for r in rows)
    return result

def main():
    matrix=scenarios(); grid=[]; best=None
    # Restricted 27-point grid. Same 120 scenarios for every retained configuration.
    for brake,turn,margin in itertools.product((.25,.40,.55),(.18,.30,.42),(.04,.08,.12)):
        p=TurnParameters(brake=brake,turn=turn,departure=brake,margin=margin)
        metrics=[TurnSimulation(library,'G',s,p).run().metrics() for s in matrix]
        a=aggregate(metrics); valid=a['valid_runs']==len(matrix)
        # Neutral turn pose needs >=40ms per frame (six approved poses); no human preference is fabricated.
        pose_valid=turn/6>=.04
        cost=a['peak_jerk']['p95']/10000+a['completion_seconds']['p95']*2
        row={'parameters':asdict(p),'valid':valid,'pose_readability':pose_valid,'cost':cost,'summary':a}; grid.append(row)
        if valid and pose_valid and (best is None or cost<best['cost']): best=row
    if best is None: best=min(grid,key=lambda r:(-r['summary']['valid_runs'],not r['pose_readability'],r['cost']))
    selected=TurnParameters(**best['parameters'])
    all_rows=[]; summaries={}
    process=psutil.Process()
    for mode in MODES:
        start=time.perf_counter(); metrics=[]
        for s in matrix:
            cpu=time.process_time(); wall=time.perf_counter()
            sim=TurnSimulation(library,mode,s,selected).run(); result=sim.metrics()
            result.update(cpu_seconds=time.process_time()-cpu, wall_seconds=time.perf_counter()-wall,
                          process_rss_mib=process.memory_info().rss/1024**2)
            metrics.append(result)
            all_rows.append({'candidate':mode,**asdict(s),**result})
        summaries[mode]={'name':MODES[mode],'runs':len(matrix),'wall_seconds':time.perf_counter()-start,**aggregate(metrics)}
        preview=TurnSimulation(library,mode,Scenario(width=640,height=240)).run()
        with (OUT/'traces'/f'{mode}-trot.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=preview.samples[0]); writer.writeheader(); writer.writerows(preview.samples)
    with (OUT/'experiment-results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=all_rows[0]); writer.writeheader(); writer.writerows(all_rows)
    (OUT/'candidate-summary.json').write_text(json.dumps(summaries,indent=2))
    (OUT/'parameter-grid.json').write_text(json.dumps(grid,indent=2))
    (OUT/'parameter-selection.json').write_text(json.dumps({'selected_candidate':'G','parameters':asdict(selected),
        'grid_count':len(grid),'runs_per_candidate':len(matrix),'selection_valid':best['valid'],
        'method':'Reject penetration >0.5 logical px, oscillation, contact errors; require six turn poses >=40ms each, then minimize p95 jerk/10000 + 2*p95 duration. Visual review follows; no human preference score inferred.',
        'score':best['cost']},indent=2))
    print(json.dumps({'selected':asdict(selected),'candidates':{k:{'valid':v['valid_runs'],'complete':v['successful_runs'],'jerk_p95':v['peak_jerk']['p95'],'time_p95':v['completion_seconds']['p95']} for k,v in summaries.items()}},indent=2))

if __name__=='__main__': main()
