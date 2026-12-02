import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/cognitive-desktop-upgrade'
package=ROOT/'dist/0.5.0/HuskyHavoc/_internal'
manifest=json.loads((ROOT/'additive-assets/manifest.json').read_text());bad=[]
for frame in manifest['frames']:
    for root in (ROOT,package):
        p=root/'additive-assets'/frame['path']
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=frame['sha256']:bad.append(str(p))
assert (package/'husky_havoc/shell_layout.cs').read_bytes()==(ROOT/'husky_havoc/shell_layout.cs').read_bytes()
archives=[]
for p in (ROOT/'dist').glob('HuskyHavoc-0.5.0-*.zip'):
    with zipfile.ZipFile(p) as z:
        leaks=[n for n in z.namelist() if 'private-layout-' in n or '/layouts/' in n]
        crc=z.testzip();assert not leaks and crc is None,(leaks,crc)
        archives.append({'file':p.name,'crc_ok':True,'private_layout_excluded':True})
assert not bad,bad
report={'additive_frames':len(manifest['frames']),'source_and_package_hash_mismatches':bad,'shell_bridge_packaged_identically':True,'archives':archives}
(OUT/'delivery-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
