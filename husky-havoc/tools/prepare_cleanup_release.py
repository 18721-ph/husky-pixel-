from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
(ROOT/'reports/cleanup-0.5.1').mkdir(exist_ok=True)
for name in ('tools/build.py','tools/archive_delivery.py','tools/verify_frozen.py','tools/check_packaged_code.py','tools/smoke_package.py','tools/verify_cognitive_delivery.py','pyproject.toml','husky_havoc/__init__.py'):
 p=ROOT/name;text=p.read_text(encoding='utf-8').replace('0.5.0','0.5.1')
 if name in ('tools/verify_frozen.py','tools/check_packaged_code.py','tools/smoke_package.py'):text=text.replace('cognitive-desktop-upgrade','cleanup-0.5.1')
 if name=='tools/verify_cognitive_delivery.py':text=text.replace("OUT=ROOT/'reports/cognitive-desktop-upgrade'","OUT=ROOT/'reports/cleanup-0.5.1'")
 p.write_text(text,encoding='utf-8')
p=ROOT/'husky_havoc/cognition.py';text=p.read_text(encoding='utf-8').replace("if c.request_direction(1 if dx>0 else -1):c.start_action('walk',True)","if c.request_direction(1 if dx>0 else -1) and c.pet.action!='walk':c.start_action('walk',True)");p.write_text(text,encoding='utf-8')
p=ROOT/'tests/test_cognitive.py';text=p.read_text(encoding='utf-8').replace('c.cognition.observe();self.advance(.1)','c.cognition.observe();c.interactions.sample((x,y),False,False,now=c.clock);self.advance(.1)');p.write_text(text,encoding='utf-8')
p=ROOT/'README.md';text=p.read_text(encoding='utf-8');first=text.index('**Current release:');last=text.index('\n',first)
text=text[:first]+'**Current release: 0.5.1.** See [movement cleanup](CLEANUP_0_5_1.md). Cursor proximity and single clicks no longer relocate the Husky. Unsupported floating, virtual UI platforms and icon parkour are removed. Older notes below are historical.'+text[last:]
text=text.replace('dist/HuskyHavoc-0.4.0-Windows-x64.zip','dist/HuskyHavoc-0.5.1-Windows-x64.zip').replace('Single/double/triple clicks select reactions;','Double/triple clicks select reactions;');p.write_text(text,encoding='utf-8')
for name in ('COGNITIVE_DESKTOP.md','KNOWN_LIMITATIONS.md','INTERACTIONS.md'):
 p=ROOT/name;text=p.read_text(encoding='utf-8');note='> Updated in 0.5.1: touch-to-move, virtual UI platforms and icon parkour are removed. See [current cleanup guide](CLEANUP_0_5_1.md); older descriptions below are historical.\n\n'
 if not text.startswith(note):p.write_text(note+text,encoding='utf-8')
print('Prepared 0.5.1')
