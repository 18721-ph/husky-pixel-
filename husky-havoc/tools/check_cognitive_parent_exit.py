"""Real child-process survival test, isolated from the user's running companion."""
import json
import subprocess
import sys
import time
from pathlib import Path
import psutil

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "cognitive-desktop-upgrade"

def main():
    rows = []
    for shell in ("powershell", "cmd"):
        pidfile = REPORT / f"{shell}-child.pid"
        child_args = [str(Path(sys.executable).with_name("pythonw.exe")), str(ROOT / "launch.py"),
                      "--smoke-seconds", "7", "--diagnostic-instance", f"cognitive-parent-{shell}",
                      "--settings", str(REPORT / "test-settings.json")]
        launcher = REPORT / f"{shell}-parent.py"
        launcher.write_text("import subprocess\nfrom pathlib import Path\n"
            + f"p=subprocess.Popen({child_args!r},close_fds=True)\n"
            + f"Path({str(pidfile)!r}).write_text(str(p.pid))\n", encoding="utf-8")
        if shell == "powershell":
            command = ["powershell", "-NoProfile", "-Command", f"& '{sys.executable}' '{launcher}'"]
        else:
            command = f'cmd.exe /d /s /c ""{sys.executable}" "{launcher}""'
        parent = subprocess.run(command, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10, capture_output=True)
        if parent.returncode:
            raise RuntimeError(parent.stderr.decode(errors="replace"))
        pid = int(pidfile.read_text()); time.sleep(2)
        alive = psutil.pid_exists(pid)
        row = {"launcher": shell, "parent_exited": True, "child_alive_after_parent_exit": alive}
        if alive:
            try: psutil.Process(pid).wait(timeout=15)
            except psutil.TimeoutExpired:
                psutil.Process(pid).terminate(); raise
        row["child_completed_smoke_lifetime"] = not psutil.pid_exists(pid)
        rows.append(row)
        assert alive, row
    (REPORT / "parent-exit.json").write_text(json.dumps(rows, indent=2))
    print(json.dumps(rows, indent=2))

if __name__ == "__main__": main()
