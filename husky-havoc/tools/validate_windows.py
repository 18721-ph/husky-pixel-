"""Native checks and measurements. Captures only this application's own widgets."""
import argparse
import ctypes
import json
import sys
import time
from pathlib import Path
from ctypes import wintypes

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import psutil
from PySide6.QtCore import QTimer, QPoint
from PySide6.QtWidgets import QApplication, QWidget
from husky_havoc.app import Companion
from husky_havoc.ui import SettingsDialog, PreviewDialog
from husky_havoc.windows import user32, foreground_fullscreen, window_fullscreen


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()
    app = QApplication([]); app.setQuitOnLastWindowClosed(False)
    foreground_before = user32.GetForegroundWindow()
    companion = Companion(app, ROOT / "validation" / "test-settings.json", seed=22)
    report = {"platform": sys.platform, "python": sys.version, "checks": {}, "samples": []}
    checks = report["checks"]
    handle = int(companion.overlay.winId())
    style = user32.GetWindowLongPtrW(handle, -20)
    checks["layered"] = bool(style & 0x80000)
    checks["clickthrough_style"] = bool(style & 0x20)
    checks["noactivate"] = bool(style & 0x08000000)
    checks["toolwindow_no_taskbar"] = bool(style & 0x80) and not bool(style & 0x40000)
    app.processEvents()
    checks["show_preserves_foreground"] = foreground_before == user32.GetForegroundWindow()
    companion.overlay.set_interactive(True)
    checks["interaction_removes_clickthrough"] = not bool(user32.GetWindowLongPtrW(handle, -20) & 0x20)
    companion.overlay.set_interactive(False)
    checks["interaction_restores_clickthrough"] = bool(user32.GetWindowLongPtrW(handle, -20) & 0x20)
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    local = QPoint(companion.pet.size // 2, companion.pet.size // 2 + 24)
    # Native hit testing takes physical coordinates. Map from Qt using the window's screen.
    screen = companion.overlay.screen(); ratio = screen.devicePixelRatio()
    logical = companion.overlay.mapToGlobal(local)
    # Use ClientToScreen to avoid virtual-desktop mixed-DPI origin conversion.
    user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    physical = wintypes.POINT(round(local.x() * ratio), round(local.y() * ratio))
    user32.ClientToScreen(handle, ctypes.byref(physical))
    checks["native_hit_test_passes_through"] = user32.WindowFromPoint(physical) != handle
    companion.set_paused(True)
    clock_before = companion.clock
    companion.tick()
    checks["pause_freezes_simulation"] = companion.clock == clock_before
    companion.set_paused(False)
    companion.set_hidden(True); checks["hide"] = not companion.overlay.isVisible()
    companion.set_hidden(False); checks["show"] = companion.overlay.isVisible()
    report["monitors"] = [{"name": s.name(), "dpi_scale": s.devicePixelRatio(),
        "geometry": s.geometry().getRect(), "work_area": s.availableGeometry().getRect()}
        for s in app.screens()]
    settings = SettingsDialog(companion.settings, companion.monitors)
    settings.show(); app.processEvents(); settings.grab().save(str(ROOT / "validation" / "settings.png")); settings.close()
    preview = PreviewDialog(companion.library, companion.renderer)
    preview.show(); app.processEvents(); preview.grab().save(str(ROOT / "validation" / "animation-studio.png")); preview.close()
    # Fullscreen check uses our own temporary window; no other application's pixels are read.
    fullscreen = QWidget(); fullscreen.setWindowTitle("Husky Havoc fullscreen validation")
    fullscreen.showFullScreen(); fullscreen.activateWindow(); app.processEvents()
    checks["fullscreen_geometry_native_window"] = window_fullscreen(int(fullscreen.winId()), handle)
    from unittest.mock import patch
    with patch("husky_havoc.app.foreground_fullscreen", return_value=True):
        companion.environment()
        checks["quiet_mode_hides_when_detector_true"] = not companion.overlay.isVisible()
    if user32.GetForegroundWindow() == int(fullscreen.winId()):
        checks["fullscreen_detection"] = foreground_fullscreen(handle)
        companion.environment(); checks["quiet_fullscreen_hides"] = not companion.overlay.isVisible()
    else:
        checks["fullscreen_detection"] = "not verified: OS did not foreground test window"
    fullscreen.close(); app.processEvents()
    companion.suppressed = False; companion.overlay.show()
    companion.environment_timer.stop()  # Stable workload, independent of user's foreground apps.
    companion.behaviour.next_at = 1e9
    companion.settings.edges = "bottom"
    companion.settings.roaming = False
    process = psutil.Process(); process.cpu_percent()
    started = time.perf_counter(); samples = report["samples"]
    measurement = QTimer()
    def sample():
        elapsed = time.perf_counter() - started
        mode = "idle" if elapsed < args.seconds / 2 else "sprint"
        if companion.pet.action != mode:
            companion.pet.surface = __import__('husky_havoc.model', fromlist=['Surface']).Surface.BOTTOM
            companion.start_action(mode, True)
        companion.action_until = companion.clock + 1000
        samples.append({"seconds": round(elapsed, 2), "mode": mode,
                        "cpu_percent_one_core": process.cpu_percent(),
                        "rss_mb": round(process.memory_info().rss / 1024**2, 2)})
        if elapsed >= args.seconds:
            measurement.stop()
            for mode in ("idle", "sprint"):
                subset = [s for s in samples if s["mode"] == mode][2:]
                if subset:
                    report[mode] = {"mean_cpu_percent_one_core": round(sum(s["cpu_percent_one_core"] for s in subset) / len(subset), 2),
                                    "peak_rss_mb": max(s["rss_mb"] for s in subset)}
            report["duration_seconds"] = round(elapsed, 2)
            report["scope"] = "Short local measurement, not an extended soak or physical mixed-DPI certification."
            (ROOT / "validation" / "windows-report.json").write_text(json.dumps(report, indent=2))
            (ROOT / "validation" / f"windows-report-{args.seconds}s.json").write_text(json.dumps(report, indent=2))
            print(json.dumps({key: value for key, value in report.items() if key != "samples"}, indent=2))
            companion.shutdown(); app.quit()
    measurement.timeout.connect(sample); measurement.start(1000)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
