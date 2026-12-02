"""Native input/persistence checks and a five-minute bounded background measurement.

Uses only our own windows; no screenshots, input injection, or activity recording.
"""
import argparse
import ctypes
import hashlib
import json
import sys
import time
from pathlib import Path
from ctypes import wintypes
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import psutil
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidget
from husky_havoc.app import Companion
from husky_havoc.windows import user32, window_fullscreen
from husky_havoc.ui import SettingsDialog
from husky_havoc.model import Surface


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--seconds", type=int, default=300)
    args = parser.parse_args()
    app = QApplication([]); app.setQuitOnLastWindowClosed(False)
    c = Companion(app, ROOT / "reports/cognitive-desktop-upgrade/measurement-settings.json", seed=42)
    c.settings.edges = "bottom"; c.settings.interaction = True; c.overlay.set_interactive(True)
    c.environment_timer.stop()  # Do not let other desktop activity alter the workload.
    c.behaviour.next_at = 1e9; c.settings.organization_enabled=False
    checks = {}; report = {"checks": checks, "samples": [], "duration_target": args.seconds}
    handle = int(c.overlay.winId())
    c.overlay.update(); app.processEvents()
    user32.WindowFromPoint.argtypes = [wintypes.POINT]; user32.WindowFromPoint.restype = wintypes.HWND
    user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]; user32.GetWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    def physical(x, y):
        ratio = c.overlay.devicePixelRatioF()
        p = wintypes.POINT(round(x * ratio), round(y * ratio)); user32.ClientToScreen(handle, ctypes.byref(p)); return p
    opaque = next((x, y) for y in range(24, c.overlay.height()) for x in range(c.overlay.width())
                  if c.overlay.alpha_hit(x, y))
    checks["interactive_opaque_pixel_hits_overlay"] = user32.WindowFromPoint(physical(*opaque)) == handle
    checks["interactive_transparent_pixel_passes"] = user32.WindowFromPoint(physical(0, 24)) != handle
    c.overlay.set_interactive(False); app.processEvents()
    checks["ghost_opaque_pixel_passes"] = user32.WindowFromPoint(physical(*opaque)) != handle
    c.overlay.set_interactive(True)
    style = user32.GetWindowLongPtrW(handle, -20)
    checks["noactivate_toolwindow_layered"] = (style & 0x08080080) == 0x08080080
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    checks["mouseactivate_returns_noactivate"] = user32.SendMessageW(handle, 0x21, 0, 0) == 3
    owner = user32.GetWindow(handle, 4)
    pid = wintypes.DWORD()
    if owner: user32.GetWindowThreadProcessId(owner, ctypes.byref(pid))
    checks["native_owner_absent_or_same_process"] = not owner or pid.value == psutil.Process().pid
    foreground = user32.GetForegroundWindow(); c.overlay.hide(); c.overlay.show(); app.processEvents()
    checks["show_preserves_foreground"] = foreground == user32.GetForegroundWindow()
    w = QWidget(); w.showMaximized(); app.processEvents()
    checks["maximized_window_not_fullscreen"] = not window_fullscreen(int(w.winId()), handle)
    w.showFullScreen(); app.processEvents()
    checks["fullscreen_window_recognized"] = window_fullscreen(int(w.winId()), handle)
    w.showMinimized(); app.processEvents()
    checks["minimized_window_not_fullscreen"] = not window_fullscreen(int(w.winId()), handle)
    w.close()
    dialog = SettingsDialog(c.settings, c.monitors); dialog.show(); app.processEvents(); dialog.close()
    c.open_preview(); c.dialogs[0].close(); app.processEvents()
    checks["auxiliary_close_retains_runtime"] = c.overlay.isVisible() and c.timer.isActive()
    report["physical_testing"] = "Automated native-window checks in the tool desktop; no physical user gestures, Explorer/VS Code close, or lock/unlock test."
    report["desktop_observation"] = {"taskbars": len(c.desktop.native.taskbars),
        "desktop_visible": c.desktop.native.desktop_visible, "visible_application_windows": len(c.desktop.native.windows),
        "network_state": c.desktop.last_network.value, "power": str(c.desktop.power.previous)}
    report["monitor_count"] = len(app.screens())
    report["foreground_available"] = bool(foreground)
    process = psutil.Process(); process.cpu_percent(); started = time.perf_counter()
    timer = QTimer(); last_mode = None; last_reaction = 0
    def sample():
        nonlocal last_mode, last_reaction
        elapsed = time.perf_counter() - started
        mode = "interactive_idle" if elapsed < args.seconds * .6 else "reactions"
        if mode != last_mode:
            c.interactions.cancel(); c.reset_position(); c.behaviour.next_at = 1e9
            last_mode = mode
        if mode == "reactions" and elapsed - last_reaction > 8:
            c.reset_position(); c.pet.x = c.area.x + c.area.width - c.pet.half_width - 180; c.start_action("sprint", True); last_reaction = elapsed
        report["samples"].append({"seconds": round(elapsed, 2), "mode": mode,
            "cpu_one_core": process.cpu_percent(), "rss_mib": round(process.memory_info().rss / 1024**2, 2),
            "children_rss_mib": round(sum(p.memory_info().rss for p in process.children(recursive=True) if p.is_running())/1024**2,2),
            "visible": c.overlay.isVisible(), "timer_active": c.timer.isActive()})
        if elapsed >= args.seconds:
            timer.stop()
            for name in ("interactive_idle", "reactions"):
                rows = [r for r in report["samples"] if r["mode"] == name][2:]
                report[name] = {"mean_cpu_one_core": round(sum(r["cpu_one_core"] for r in rows) / len(rows), 2),
                               "peak_rss_mib": max(r["rss_mib"] for r in rows),
                               "rss_first_last_mib": [rows[0]["rss_mib"], rows[-1]["rss_mib"]]}
            checks["remained_visible_and_running"] = all(s["visible"] and s["timer_active"] for s in report["samples"])
            report["elapsed"] = round(elapsed, 2)
            # Exercise the actual tray Exit QAction signal; QApplication owns final shutdown.
            c.menu.actions()[-1].trigger()
    app.aboutToQuit.connect(c.shutdown)
    timer.timeout.connect(sample); timer.start(1000)
    result = app.exec()
    checks["tray_exit_stopped_timers"] = not c.timer.isActive() and not c.cursor_timer.isActive()
    checks["event_loop_exit_code"] = result
    baseline = json.loads((ROOT / "validation/upgrade/visual-baseline.json").read_text())
    changed = [name for name, digest in baseline.items() if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    report["asset_verification"] = {"files": len(baseline), "changed": changed}
    (ROOT / "reports/cognitive-desktop-upgrade/native-performance.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}, indent=2))
    return 0 if not changed and all(v is True for k, v in checks.items() if k != "event_loop_exit_code") else 1

if __name__ == "__main__": raise SystemExit(main())
