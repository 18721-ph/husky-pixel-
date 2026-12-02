"""Render only our isolated studio widget under independent Qt scale factors."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/locomotion-research'
script='''
import json,sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from husky_havoc.animation import Library
from husky_havoc.renderer import SpriteRenderer
from husky_havoc.locomotion_studio import LocomotionDialog
app=QApplication([]);lib=Library(Path('assets/manifest.json'))
d=LocomotionDialog(lib,SpriteRenderer(lib));d.pause.setChecked(True);d.time=1.7;d.tick();d.show();app.processEvents()
im=d.canvas.grab();ratio=d.canvas.devicePixelRatioF()
assert abs(im.width()-640*ratio)<2
assert abs(im.height()-450*ratio)<2
assert im.save('reports/locomotion-research/visual-comparisons/qt-scale-'+sys.argv[1]+'.png')
print(json.dumps({'requested_scale':sys.argv[1],'device_pixel_ratio':ratio,'logical_size':[640,450],'physical_size':[im.width(),im.height()],'passed':True}))
d.close()
'''
rows=[]
for scale in ('1','1.25','1.5','2'):
    result=subprocess.run([sys.executable,'-c',script,scale],cwd=ROOT,env=dict(os.environ,QT_SCALE_FACTOR=scale),capture_output=True,text=True,check=True)
    rows.append(json.loads(result.stdout.strip()))
(OUT/'dpi-rendering.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
