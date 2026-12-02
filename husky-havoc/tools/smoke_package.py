"""Exercise the built executable and singleton without requiring installed Python in it."""
import ctypes
import hashlib
import json
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    executable = ROOT / "dist" / "0.5.0" / "HuskyHavoc" / "HuskyHavoc.exe"
    args = [str(executable), "--smoke-seconds", "15", "--diagnostic-instance", "cognitive-package-smoke", "--settings", str(ROOT / "reports" / "cognitive-desktop-upgrade" / "package-settings.json")]
    started = time.perf_counter()
    process = subprocess.Popen(args, cwd=executable.parent, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(2)
        alive = process.poll() is None
        native = ctypes.WinDLL("user32", use_last_error=True)
        native.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        native.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        native.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        styles = []
        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        @callback_type
        def visitor(window, parameter):
            pid = wintypes.DWORD()
            native.GetWindowThreadProcessId(window, ctypes.byref(pid))
            if pid.value == process.pid:
                styles.append(native.GetWindowLongPtrW(window, -20))
            return True
        native.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
        deadline=time.perf_counter()+10
        while process.poll() is None and time.perf_counter()<deadline:
            styles.clear();native.EnumWindows(visitor, 0)
            if any((style & 0x08080080)==0x08080080 for style in styles):break
            time.sleep(.1)
        ready_seconds=time.perf_counter()-started
        second_start = time.perf_counter()
        second = subprocess.run(args, cwd=executable.parent, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10)
        singleton_time = time.perf_counter() - second_start
        code = process.wait(timeout=20)
        report = {"alive_after_two_seconds": alive, "exit_code": code,
                  "elapsed_seconds": round(time.perf_counter() - started, 2),
                  "overlay_observed_after_seconds":round(ready_seconds,2),
                  "native_overlay_present": any((style & 0x08080080) == 0x08080080 for style in styles),
                  "second_instance_exit_code": second.returncode,
                  "second_instance_elapsed_seconds": round(singleton_time, 2),
                  "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest()}
        (ROOT / "reports" / "cognitive-desktop-upgrade" / "packaged-smoke.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
        assert alive and code == 0 and second.returncode == 0 and report["native_overlay_present"]
    finally:
        if process.poll() is None:
            process.terminate(); process.wait(timeout=5)


if __name__ == "__main__":
    main()
