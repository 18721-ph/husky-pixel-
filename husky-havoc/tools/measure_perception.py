"""Measure bounded metadata probes without reading application content."""
import sys,json,time,threading
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from husky_havoc.semantic_perception import probe
OUT=ROOT/'reports/cognitive-desktop-upgrade'
audit=json.loads((OUT/'application-audit.json').read_text());rows=[]
for window in audit['accessible_windows'][:2]:
    samples=[];state={'pid':None};done=threading.Event()
    def callback(p):state['pid']=p.pid if p else None
    def sample():
        while not done.wait(.02):
            if state['pid']:
                try:
                    p=psutil.Process(state['pid']);cpu=p.cpu_times()
                    samples.append((p.memory_info().rss/1024**2,cpu.user+cpu.system))
                except psutil.Error:pass
    worker=threading.Thread(target=sample);worker.start();start=time.perf_counter()
    result=probe(window['handle'],callback);elapsed=time.perf_counter()-start;done.set();worker.join()
    rows.append({'application':window['application'],'status':result['status'],'elapsed_seconds':elapsed,
      'sampled_peak_child_rss_mib':max((s[0] for s in samples),default=0),
      'sampled_child_cpu_seconds':max((s[1] for s in samples),default=0),
      'samples':len(samples)})
report={'scope':'Two live role/bounds-only probes; sampled child costs, not continuous companion workload. Last milliseconds may be missed. No page content queries.', 'probes':rows}
(OUT/'perception-performance.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
