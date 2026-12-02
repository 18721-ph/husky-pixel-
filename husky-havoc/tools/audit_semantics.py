"""Read only role/focus/rect metadata from the representative currently open windows."""
import sys,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from husky_havoc.semantic_perception import probe
from husky_havoc.windows import window_fullscreen
audit=json.loads((ROOT/'reports/cognitive-desktop-upgrade/application-audit.json').read_text())
rows=[]
for w in audit['accessible_windows'][:5]:
    start=time.perf_counter();data=probe(w['handle'])
    rows.append({'application':w['application'],'category':w['category'],'metadata':data,'seconds':time.perf_counter()-start,
        'maximized':w['maximized'],'scope':'No Name, Value, Text, URL or content queries. No window switching or tab creation.'})
(ROOT/'reports/cognitive-desktop-upgrade/semantic-compatibility.json').write_text(json.dumps(rows,indent=2))
print(json.dumps([{'application':r['application'],'status':r['metadata']['status'],'roles':sorted(set(x['role'] for x in r['metadata']['regions'])),'regions':len(r['metadata']['regions'])} for r in rows],indent=2))
