"""Render approved sprites into isolated comparisons, with no desktop capture."""
import base64,json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from husky_havoc.animation import Library
from husky_havoc.locomotion_lab import TurnSimulation,Scenario
from husky_havoc.turning import MODES
OUT=ROOT/'reports/locomotion-research'; V=OUT/'visual-comparisons'
library=Library(ROOT/'assets/manifest.json')
sims={m:TurnSimulation(library,m,Scenario(width=640,height=240)).run() for m in MODES}
cache={}
def frame(row):
    f=library.clips[row['animation']].frames[row['frame_index']]
    key=(f.path,row['render_facing'])
    if key not in cache:
        im=Image.open(library.root/f.path).convert('RGBA').resize((128,128),Image.Resampling.NEAREST)
        cache[key]=ImageOps.mirror(im) if key[1]<0 else im
    return cache[key]
def scene(mode,t):
    row=min(sims[mode].samples,key=lambda r:abs(r['timestamp']-t))
    im=Image.new('RGBA',(640,240),'#203246'); d=ImageDraw.Draw(im)
    d.line((0,210,640,210),fill='#597489'); d.text((12,12),f'{mode} | {MODES[mode]}',fill='white')
    d.text((12,32),f"{t:.2f}s | {row['turning_phase']} | {row['velocity']:.1f} px/s | frame {row['frame_index']+1}",fill='#a9e4fc')
    im.alpha_composite(frame(row),(round(row['position']-64),round(210-116-(240-row['ground_anchor']))))
    return im.convert('RGB')
duration=max(s.time for s in sims.values())+.5
for mode in MODES:
    frames=[scene(mode,i/30) for i in range(math.ceil(duration*30))]
    frames[0].save(V/f'{mode}.gif',save_all=True,append_images=frames[1:],duration=33,loop=0)
frames=[]
for i in range(math.ceil(duration*30)):
    im=Image.new('RGB',(640,480)); im.paste(scene('A',i/30),(0,0)); im.paste(scene('G',i/30),(0,240)); frames.append(im)
frames[0].save(V/'before-after.gif',save_all=True,append_images=frames[1:],duration=33,loop=0)
times=[.4,.8,1.1,1.25,1.4,1.7,2.0,2.3]
sheet=Image.new('RGB',(1280,240*len(times)))
for i,t in enumerate(times):
    sheet.paste(scene('A',t),(0,i*240)); sheet.paste(scene('G',t),(640,i*240))
sheet.save(V/'contact-comparison.png')
sprites={}
for name in ('walk','trot','sprint','idle','turn','jump'):
    sprites[name]=['data:image/png;base64,'+base64.b64encode((library.root/f.path).read_bytes()).decode() for f in library.clips[name].frames]
data={m:s.samples for m,s in sims.items()}
html='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Husky Havoc turning comparison</title>
<style>body{background:#101b29;color:#e7edf5;font:16px system-ui;margin:24px}button,select,input{margin:8px;padding:8px}canvas{display:block;margin-top:12px;image-rendering:pixelated}p{max-width:900px}</style>
<h1>Husky Havoc · turning comparisons</h1><p>Approved artwork, 128 logical pixels. Same starting position and trot speed. These are isolated simulations, not desktop recordings. Paw contact is approximate.</p>
<select id="left"></select><select id="right"></select><button id="play">Pause</button><button id="step">Step 1/60 s</button><select id="rate"><option value="1">1× real time</option><option value=".25">0.25× slow motion</option></select><br>
<input id="seek" type="range" min="0" step=".008333" style="width:620px"><span id="time"></span><canvas id="a" width="640" height="240"></canvas><canvas id="b" width="640" height="240"></canvas>
<p>Ground line and phase overlays are diagnostic additions. No crossfades, smoothing, stretching, or new character art.</p><script>
const traces=TRACES,sources=SPRITES,names=NAMES; let t=0,playing=true,last=0;
const imgs={};for(const [k,arr] of Object.entries(sources)){imgs[k]=arr.map(src=>{let i=new Image;i.src=src;return i})}
const l=document.querySelector('#left'),r=document.querySelector('#right'),seek=document.querySelector('#seek');
for(const [k,v] of Object.entries(names)){l.add(new Option(k+' — '+v,k));r.add(new Option(k+' — '+v,k))}l.value='A';r.value='G';seek.max=DURATION;
function draw(id,mode){let rows=traces[mode],row=rows.reduce((best,x)=>Math.abs(x.timestamp-t)<Math.abs(best.timestamp-t)?x:best,rows[0]),c=document.getElementById(id).getContext('2d');c.imageSmoothingEnabled=false;c.fillStyle='#203246';c.fillRect(0,0,640,240);c.strokeStyle='#597489';c.beginPath();c.moveTo(0,210);c.lineTo(640,210);c.stroke();c.fillStyle='#dbe7f2';c.font='14px system-ui';c.fillText(mode+' · '+names[mode],12,22);c.fillText(row.turning_phase+' | '+row.velocity.toFixed(1)+' px/s | frame '+(row.frame_index+1),12,44);c.save();c.translate(Math.round(row.position),Math.round(210-116-(240-row.ground_anchor)));c.scale(row.render_facing,1);let im=imgs[row.animation][row.frame_index];if(im.complete)c.drawImage(im,-64,0,128,128);c.restore()}
function render(){draw('a',l.value);draw('b',r.value);seek.value=t;document.querySelector('#time').textContent=t.toFixed(2)+' s'}
document.querySelector('#play').onclick=()=>{playing=!playing;document.querySelector('#play').textContent=playing?'Pause':'Play'};
document.querySelector('#step').onclick=()=>{playing=false;document.querySelector('#play').textContent='Play';t=Math.min(+seek.max,t+1/60);render()};seek.oninput=()=>{t=+seek.value;render()};
function tick(now){if(last&&playing){t+=Math.min(.1,(now-last)/1000)*+document.querySelector('#rate').value;if(t>+seek.max)t=0}last=now;render();requestAnimationFrame(tick)}requestAnimationFrame(tick);
</script></html>'''
html=html.replace('TRACES',json.dumps(data)).replace('SPRITES',json.dumps(sprites)).replace('NAMES',json.dumps(MODES)).replace('DURATION',str(duration))
(V/'comparison.html').write_text(html,encoding='utf-8')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(4,1,figsize=(12,11),sharex=True)
for mode,sim in sims.items():
    for ax,key in zip(axes,('position','velocity','acceleration','jerk')):
        ax.plot([r['timestamp'] for r in sim.samples],[r[key] for r in sim.samples],label=mode,linewidth=1)
        ax.set_ylabel(key+'\n(logical px'+{'position':'','velocity':'/s','acceleration':'/s²','jerk':'/s³'}[key]+')');ax.grid(alpha=.2)
axes[0].legend(ncol=7);axes[-1].set_xlabel('Time (s)');fig.suptitle('Identical 128 px trot approach · fixed 120 Hz derivative sampling')
fig.tight_layout();fig.savefig(OUT/'plots'/'kinematics.png',dpi=140);fig.savefig(OUT/'plots'/'kinematics.svg');plt.close(fig)
print('Rendered A–G GIFs, before/after, contact sheet, interactive HTML, and plots')
