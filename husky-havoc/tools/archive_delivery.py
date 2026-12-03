"""Refresh portable documentation, archive full project source, and record hashes."""
import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.5.1"
destination = ROOT / "dist" / VERSION / "HuskyHavoc"
shutil.copytree(ROOT/'additive-assets',destination/'additive-assets',dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('candidate-sheet.png','clean-sheet.png'))
for path in [*ROOT.glob("*.md"), ROOT / "LICENSE"]:
    shutil.copy2(path, destination / path.name)
review = destination / "validation"; review.mkdir(exist_ok=True)
for name in ("desktop-scale.png", "settings.png", "animation-studio.png", "QA.md", "windows-report.json", "packaged-smoke.json"):
    shutil.copy2(ROOT / "validation" / name, review / name)
provenance = destination / "assets" / "source"; provenance.mkdir(parents=True, exist_ok=True)
shutil.copy2(ROOT / "assets" / "source" / "PROVENANCE.md", provenance / "PROVENANCE.md")
shutil.copytree(ROOT / "validation" / "upgrade", review / "upgrade", dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("*.log", "*.pid", "*-parent.py"))
shutil.copytree(ROOT / "validation" / "desktop", review / "desktop", dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("*.log", "*.pid", "*-parent.py"))
shutil.copytree(ROOT / "reports" / "locomotion-research", destination / "reports" / "locomotion-research", dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("*.log", "*.pid", "*-parent.py"))
shutil.copytree(ROOT / "reports" / "cognitive-desktop-upgrade", destination / "reports" / "cognitive-desktop-upgrade", dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("*.log", "*.pid", "*-parent.py", "private-layout-*.json", "layouts"))
shutil.copytree(ROOT / "reports" / "cleanup-0.5.1", destination / "reports" / "cleanup-0.5.1", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.log", "*.pid", "*-parent.py", "layouts"))
shutil.make_archive(str(ROOT / "dist" / f"HuskyHavoc-{VERSION}-Windows-x64"), "zip", ROOT / "dist" / VERSION, "HuskyHavoc")
with zipfile.ZipFile(ROOT / "dist" / f"HuskyHavoc-{VERSION}-Source.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if path.is_file() and path.suffix not in (".log", ".pid") and not path.name.endswith("-parent.py") and not path.name.startswith("private-layout-") and not any(part in (".venv", "build", "dist", "__pycache__", ".uv-cache", "browser-test-profile", "layouts") for part in relative.parts):
            archive.write(path, Path("husky-havoc") / relative)
artifacts = [destination / "HuskyHavoc.exe", ROOT / "dist" / f"HuskyHavoc-{VERSION}-Windows-x64.zip", ROOT / "dist" / f"HuskyHavoc-{VERSION}-Source.zip"]
lines = []
for path in artifacts:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    lines.append(f"{digest}  {path.relative_to(ROOT).as_posix()}")
    print(f"{path.name}: {path.stat().st_size / 1024**2:.2f} MiB")
(ROOT / "dist" / f"SHA256SUMS-{VERSION}.txt").write_text("\n".join(lines) + "\n")
