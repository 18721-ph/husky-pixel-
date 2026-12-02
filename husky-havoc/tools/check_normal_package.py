"""Verify a normal packaged launch survives its launcher without any smoke timer.

Only the isolated diagnostic process created here is terminated for cleanup.
"""
import json
import subprocess
import sys
import time
from pathlib import Path
import psutil

ROOT = Path(__file__).resolve().parents[1]
output = ROOT / "validation/desktop"
executable = ROOT / "dist/0.3.0/HuskyHavoc/HuskyHavoc.exe"
pidfile = output / "normal-package.pid"
launcher = output / "normal-package-parent.py"
arguments = [str(executable), "--diagnostic-instance", "desktop-normal-package-persistence",
             "--settings", str(output / "normal-package-settings.json")]
launcher.write_text("import subprocess\nfrom pathlib import Path\n"
    + f"p=subprocess.Popen({arguments!r},close_fds=True)\n"
    + f"Path({str(pidfile)!r}).write_text(str(p.pid))\n")
parent = subprocess.run([sys.executable, str(launcher)], creationflags=subprocess.CREATE_NO_WINDOW, timeout=10)
process = psutil.Process(int(pidfile.read_text()))
try:
    samples = []
    for _ in range(12):
        time.sleep(1)
        samples.append(process.is_running())
    report = {"normal_launch_without_smoke_timer": True, "parent_exited": parent.returncode == 0,
              "alive_for_twelve_seconds_after_parent_exit": all(samples),
              "cleanup": "Only this tool's isolated diagnostic child was terminated after observation."}
    (output / "normal-package-persistence.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    assert all(samples)
finally:
    if process.is_running(): process.terminate(); process.wait(timeout=10)
