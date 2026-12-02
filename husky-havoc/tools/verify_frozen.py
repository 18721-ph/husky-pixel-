import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
baseline = json.loads((ROOT / "validation/upgrade/visual-baseline.json").read_text())
changed = [name for name, digest in baseline.items()
           if not (ROOT / name).is_file() or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
new_assets = [p.relative_to(ROOT).as_posix() for p in (ROOT / "assets").rglob("*")
              if p.is_file() and p.relative_to(ROOT).as_posix() not in baseline]
packaged = ROOT / "dist/0.5.0/HuskyHavoc/_internal/assets"
package_mismatches = []
required = ['manifest.json','icon.png']
manifest = json.loads((ROOT/'assets/manifest.json').read_text())
required += [frame['path'] for clip in manifest['animations'].values() for frame in clip['frames']]
required += [p.relative_to(ROOT/'assets').as_posix() for p in (ROOT/'assets/sounds').glob('*.wav')]
missing_packaged = [name for name in required if not (packaged/name).is_file()]
if packaged.exists():
    for path in packaged.rglob("*"):
        if path.is_file():
            key = "assets/" + path.relative_to(packaged).as_posix()
            if key not in baseline or hashlib.sha256(path.read_bytes()).hexdigest() != baseline[key]:
                package_mismatches.append(key)
report = {"frozen_files": len(baseline), "changed_or_missing": changed, "new_assets": new_assets,
          "packaged_assets_checked": packaged.exists(), "packaged_mismatches": package_mismatches,
          "missing_packaged_assets": missing_packaged}
(ROOT / "reports/cognitive-desktop-upgrade/visual-verification.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
raise SystemExit(1 if changed or new_assets or package_mismatches or missing_packaged else 0)
