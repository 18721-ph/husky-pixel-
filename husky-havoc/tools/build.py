"""Build the portable folder and ZIP without changing PowerShell execution policy."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.5.0"


def main():
    os.chdir(ROOT)
    env = dict(os.environ, PYINSTALLER_CONFIG_DIR=str(ROOT / "build" / "pyinstaller-cache"))
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--onedir",
        "--name", "HuskyHavoc", "--distpath", f"dist/{VERSION}", "--workpath", f"build/{VERSION}",
        "--add-data", "additive-assets/manifest.json;additive-assets", "--add-data", "additive-assets/bipedal/frames;additive-assets/bipedal/frames",
        "--add-data", "husky_havoc/shell_layout.cs;husky_havoc",
        "--icon", "assets/icon.ico", "--add-data", "assets/manifest.json;assets",
        "--add-data", "assets/frames;assets/frames", "--add-data", "assets/icon.png;assets",
        "--add-data", "assets/sounds;assets/sounds", "--exclude-module", "PySide6.QtWebEngineCore",
        "--exclude-module", "PySide6.QtWebEngineWidgets", "--exclude-module", "PySide6.QtQml",
        "--exclude-module", "PySide6.QtQuick", "launch.py"], env=env, check=True)
    destination = ROOT / "dist" / VERSION / "HuskyHavoc"
    for path in [*ROOT.glob("*.md"), ROOT / "LICENSE"]:
        shutil.copy2(path, destination / path.name)
    review = destination / "validation"; review.mkdir(exist_ok=True)
    for name in ("desktop-scale.png", "settings.png", "animation-studio.png", "QA.md", "windows-report.json"):
        if (ROOT / "validation" / name).is_file(): shutil.copy2(ROOT / "validation" / name, review / name)
    provenance = destination / "assets" / "source"; provenance.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "assets" / "source" / "PROVENANCE.md", provenance / "PROVENANCE.md")
    licenses = destination / "licenses"; licenses.mkdir(exist_ok=True)
    if (ROOT / "licenses").is_dir():
        shutil.copytree(ROOT / "licenses", licenses, dirs_exist_ok=True)
    site = ROOT / ".venv" / "Lib" / "site-packages"
    for package in ("pyside6", "pyside6_essentials", "pyside6_addons", "shiboken6"):
        for info in site.glob(f"{package}-*.dist-info"):
            if (info / "licenses").is_dir():
                shutil.copytree(info / "licenses", licenses / package, dirs_exist_ok=True)
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.exists(): shutil.copy2(python_license, licenses / "Python-LICENSE.txt")
    subprocess.run([sys.executable, str(ROOT / "tools/check_packaged_code.py")], check=True)
    subprocess.run([sys.executable, str(ROOT / "tools/verify_frozen.py")], check=True)
    shutil.make_archive(str(ROOT / "dist" / f"HuskyHavoc-{VERSION}-Windows-x64"), "zip", ROOT / "dist" / VERSION, "HuskyHavoc")
    print(f"Portable build: dist/{VERSION}/HuskyHavoc/HuskyHavoc.exe")


if __name__ == "__main__":
    main()
