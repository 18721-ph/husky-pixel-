"""Slice additive generated cells and annotate anchors; approved assets are never edited."""
from pathlib import Path
from PIL import Image,ImageDraw
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'additive-assets/bipedal';out=folder/'frames';out.mkdir(exist_ok=True)
sheet=Image.open(folder/'registered-sheet.png').convert('RGBA');assert sheet.size==(1536,1024)
frames=[];preview=[]
for index in range(24):
    x=index%6*256;y=index//6*256;frame=sheet.crop((x,y,x+256,y+256))
    opaque=frame.getchannel('A').point(lambda a:255 if a>128 else 0);bounds=opaque.getbbox();assert bounds
    assert 0<bounds[0]<bounds[2]<256 and 0<bounds[1]<bounds[3]<256, (index,bounds)
    anchor=(128,bounds[3]-1)
    path=out/f'{index:02}.png';frame.save(path)
    frames.append({'path':f'bipedal/frames/{index:02}.png','duration_ms':80,'anchor':anchor,'bounds':bounds,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    im=Image.new('RGBA',(128,152),'#203246');im.alpha_composite(frame.resize((128,128),Image.Resampling.NEAREST),(0,12));ImageDraw.Draw(im).text((4,138),str(index),fill='white');preview.append(im.convert('RGB'))
manifest={'name':'bipedal','loop':False,'interruptible':False,'recovery':'idle','frames':frames,'max_upright_seconds':.96,
 'provenance':'Built-in imagegen; separate additive sheet; approved reference turn-contact.png; no original files modified.',
 'review':'Identity and alpha visually reviewed on cyan and dark backgrounds; short stylized balance only, not validated canine biomechanics. Per-cell foot anchors; no human-like long walk.'}
(ROOT/'additive-assets/manifest.json').write_text(json.dumps(manifest,indent=2))
preview[0].save(ROOT/'reports/cognitive-desktop-upgrade/previews/bipedal.gif',save_all=True,append_images=preview[1:],duration=80,loop=0)
report={'original_assets_modified':False,'sheet_size':sheet.size,'frames':len(frames),'alpha_range':sheet.getchannel('A').getextrema(),'duration_seconds':1.92,'foot_anchor_range':[min(f['anchor'][1] for f in frames),max(f['anchor'][1] for f in frames)],'runtime_gate':'reviewed short stunt; prolonged bipedal walking excluded','frames':frames}
(ROOT/'reports/cognitive-desktop-upgrade/animation-consistency.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='frames'})
