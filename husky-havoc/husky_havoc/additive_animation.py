"""Load separately hashed new movement without modifying the approved manifest."""
import json,hashlib
from .animation import Clip,Frame
def load_additive(library,root):
    manifest=root/'manifest.json'
    if not manifest.is_file():return False
    data=json.loads(manifest.read_text());frames=[]
    for f in data['frames']:
        path=(root/f['path']).resolve()
        if not path.is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest()!=f['sha256']:return False
        frames.append(Frame(str(path),f['duration_ms']/1000,tuple(f['anchor']),tuple(f['bounds']),()))
    library.clips['bipedal']=Clip('bipedal',tuple(frames),False,False,'idle',())
    return True
