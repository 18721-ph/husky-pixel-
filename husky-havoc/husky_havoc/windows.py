"""All native coordinates and handles stay in this module. No activity recording."""
import ctypes
import sys
from ctypes import wintypes

IS_WINDOWS = sys.platform == "win32"
if IS_WINDOWS:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsZoomed.argtypes = [wintypes.HWND]
    user32.GetShellWindow.restype = wintypes.HWND

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]


def overlay_styles(handle, interactive=False):
    if not IS_WINDOWS:
        return 0
    style = user32.GetWindowLongPtrW(handle, -20)
    style |= 0x08000000 | 0x00000080 | 0x00080000  # NOACTIVATE TOOLWINDOW LAYERED
    style &= ~0x00040000  # APPWINDOW
    style = style & ~0x20 if interactive else style | 0x20
    ctypes.set_last_error(0)
    previous = user32.SetWindowLongPtrW(handle, -20, style)
    if previous == 0 and ctypes.get_last_error():
        raise ctypes.WinError(ctypes.get_last_error())
    return user32.GetWindowLongPtrW(handle, -20)


def foreground_fullscreen(overlay_handle):
    if not IS_WINDOWS:
        return False
    foreground = user32.GetForegroundWindow()
    return window_fullscreen(foreground, overlay_handle)


def window_fullscreen(foreground, overlay_handle):
    """Geometry predicate separated for deterministic native-window tests."""
    if not IS_WINDOWS:
        return False
    if not foreground or foreground == overlay_handle:
        return False
    if foreground == user32.GetShellWindow() or not user32.IsWindowVisible(foreground) or user32.IsIconic(foreground):
        return False
    # Maximized, captioned application windows are ordinary desktop windows.
    # Their outer frame can cover a monitor when the taskbar auto-hides.
    style = user32.GetWindowLongPtrW(foreground, -16)
    if user32.IsZoomed(foreground):
        return False
    if style & 0x40000000 or user32.GetWindowLongPtrW(foreground,-20) & 0x80:
        return False
    name = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(foreground, name, 256)
    if name.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
        return False
    # Only suppress the companion when the foreground application is on its monitor.
    monitor = user32.MonitorFromWindow(foreground, 2)
    if monitor != user32.MonitorFromWindow(overlay_handle, 2):
        return False
    rect = wintypes.RECT()
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(info)
    if not user32.GetWindowRect(foreground, ctypes.byref(rect)) or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    m = info.rcMonitor
    return rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom


def set_startup(enabled):
    if not IS_WINDOWS:
        return
    import winreg
    from pathlib import Path
    if getattr(sys, "frozen", False):
        command = f'"{sys.executable}"'
    else:
        executable = Path(sys.executable).with_name("pythonw.exe")
        launcher = Path(__file__).resolve().parents[1] / "launch.py"
        command = f'"{executable}" "{launcher}"'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
        if enabled:
            winreg.SetValueEx(key, "HuskyHavoc", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "HuskyHavoc")
            except FileNotFoundError:
                pass
