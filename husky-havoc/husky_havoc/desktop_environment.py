"""Read-only native geometry. No window text, screenshots, or application contents."""
import ctypes as C
import os
from ctypes import wintypes as W
from dataclasses import dataclass
from .windows import IS_WINDOWS, user32, MONITORINFO


@dataclass(frozen=True)
class Rect:
    left: float
    top: float
    right: float
    bottom: float

    def contains(self, x, y):
        return self.left <= x < self.right and self.top <= y < self.bottom

    def overlaps(self, other):
        return self.left < other.right and self.right > other.left and self.top < other.bottom and self.bottom > other.top


@dataclass(frozen=True)
class WindowSurface:
    handle: int
    rect: Rect


@dataclass(frozen=True)
class Taskbar:
    handle: int
    rect: Rect
    edge: int
    autohide: bool


class APPBARDATA(C.Structure):
    _fields_ = [('cbSize', W.DWORD), ('hWnd', W.HWND), ('uCallbackMessage', W.UINT),
                ('uEdge', W.UINT), ('rc', W.RECT), ('lParam', W.LPARAM)]


class DesktopEnvironment:
    def __init__(self, own_handle=0):
        self.own_handle = own_handle
        self.windows = []
        self.taskbars = []
        self.desktop_visible = False
        self.foreground_available = False
        self.shell_handles = []
        self.monitors = []
        self.revision = 0
        if IS_WINDOWS:
            user32.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
            user32.FindWindowExW.argtypes = [W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR]
            user32.FindWindowExW.restype = W.HWND
            user32.GetAncestor.argtypes = [W.HWND, W.UINT]; user32.GetAncestor.restype = W.HWND
            user32.WindowFromPoint.argtypes = [W.POINT]; user32.WindowFromPoint.restype = W.HWND
            self.shell = C.WinDLL('shell32')
            self.shell.SHAppBarMessage.argtypes = [W.DWORD, C.POINTER(APPBARDATA)]
            self.shell.SHAppBarMessage.restype = C.c_size_t
            self.dwm = C.WinDLL('dwmapi')
            self.dwm.DwmGetWindowAttribute.argtypes = [W.HWND, W.DWORD, C.c_void_p, W.DWORD]

    @staticmethod
    def class_name(handle):
        text = C.create_unicode_buffer(128)
        user32.GetClassNameW(handle, text, len(text))
        return text.value

    @staticmethod
    def rect(handle):
        r = W.RECT()
        if user32.GetWindowRect(handle, C.byref(r)):
            return Rect(r.left, r.top, r.right, r.bottom)

    def scan(self):
        if not IS_WINDOWS: return
        windows, shells, bars = [], [], []
        callback_type = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        def visit(handle, _):
            kind = self.class_name(handle)
            if kind in ('Progman', 'WorkerW'): shells.append(int(handle))
            if kind in ('Shell_TrayWnd', 'Shell_SecondaryTrayWnd'): bars.append(int(handle)); return True
            if kind in ('Progman', 'WorkerW') or not user32.IsWindowVisible(handle) or user32.IsIconic(handle): return True
            pid = W.DWORD(); user32.GetWindowThreadProcessId(handle, C.byref(pid))
            if pid.value == os.getpid(): return True
            cloaked = W.DWORD()
            if self.dwm.DwmGetWindowAttribute(handle, 14, C.byref(cloaked), 4) != 0 or cloaked.value: return True
            style = user32.GetWindowLongPtrW(handle, -20)
            if style & 0x80: return True
            rect = self.rect(handle)
            if rect and rect.right - rect.left >= 120 and rect.bottom - rect.top >= 70:
                windows.append(WindowSurface(int(handle), rect))
            return True
        user32.EnumWindows(callback_type(visit), 0)
        self.windows, self.shell_handles = windows[:128], shells
        fg = user32.GetForegroundWindow()
        self.foreground_available = bool(fg)
        self.desktop_visible = bool(fg and int(fg) in shells)
        self.taskbars = self.read_taskbars(bars)
        self.revision += 1

    def read_taskbars(self, handles=None):
        if not IS_WINDOWS: return []
        handles = handles if handles is not None else [b.handle for b in self.taskbars]
        result = []
        for handle in handles:
            rect = self.rect(handle)
            if not rect: continue
            monitor = user32.MonitorFromWindow(handle, 2)
            info = MONITORINFO(); info.cbSize = C.sizeof(info)
            if not user32.GetMonitorInfoW(monitor, C.byref(info)): continue
            m = info.rcMonitor
            data = APPBARDATA(); data.cbSize = C.sizeof(data); data.hWnd = handle
            state = self.shell.SHAppBarMessage(4, C.byref(data))  # ABM_GETSTATE
            position = APPBARDATA(); position.cbSize = C.sizeof(position)
            has_position = self.shell.SHAppBarMessage(5, C.byref(position))  # GETTASKBARPOS
            edge = 3 if rect.right - rect.left > rect.bottom - rect.top and rect.top > (m.top + m.bottom)/2 else 1
            if rect.right - rect.left < rect.bottom - rect.top:
                edge = 0 if rect.left < (m.left + m.right)/2 else 2
            if self.class_name(handle) == 'Shell_TrayWnd' and has_position: edge = position.uEdge
            query = APPBARDATA(); query.cbSize = C.sizeof(query); query.uEdge = edge; query.rc = m
            auto = self.shell.SHAppBarMessage(11, C.byref(query))  # GETAUTOHIDEBAREX
            if user32.IsWindowVisible(handle): result.append(Taskbar(handle, rect, edge, bool(auto or state & 1)))
        return result

    def exposed(self, rect):
        """Conservative desktop-only gate and point hit; no assumption that UIA 'onscreen' means uncovered."""
        if not self.desktop_visible: return False
        if any(w.rect.overlaps(rect) for w in self.windows): return False
        p = W.POINT(round((rect.left+rect.right)/2), round((rect.top+rect.bottom)/2))
        hit = user32.WindowFromPoint(p)
        if int(hit or 0) == self.own_handle: return True
        pid=W.DWORD()
        if hit: user32.GetWindowThreadProcessId(hit,C.byref(pid))
        if pid.value==os.getpid(): return True  # A temporary prop must not occlude its own target.
        return bool(hit and int(user32.GetAncestor(hit, 2) or 0) in self.shell_handles)

    def monitor_rect(self, screen):
        # Match native device name to QScreen; Qt uses logical sizes with native desktop origins.
        class INFOEX(C.Structure):
            _fields_ = MONITORINFO._fields_ + [('device', W.WCHAR * 32)]
        result = []
        cb = C.WINFUNCTYPE(W.BOOL, W.HMONITOR, W.HDC, C.POINTER(W.RECT), W.LPARAM)
        get_info = C.WinDLL('user32').GetMonitorInfoW
        get_info.argtypes = [W.HMONITOR, C.c_void_p]
        def visit(handle, dc, rect, data):
            info = INFOEX(); info.cbSize = C.sizeof(info)
            if get_info(handle, C.byref(info)) and info.device == screen.name():
                r = info.rcMonitor; result.append(Rect(r.left,r.top,r.right,r.bottom))
            return True
        user32.EnumDisplayMonitors(None, None, cb(visit), 0)
        if result: return result[0]
        g = screen.geometry(); d = screen.devicePixelRatio()
        return Rect(g.x(), g.y(), g.x()+g.width()*d, g.y()+g.height()*d)


def logical_rect(rect, native_monitor, screen):
    g = screen.geometry(); d = screen.devicePixelRatio()
    return Rect(g.x()+(rect.left-native_monitor.left)/d, g.y()+(rect.top-native_monitor.top)/d,
                g.x()+(rect.right-native_monitor.left)/d, g.y()+(rect.bottom-native_monitor.top)/d)
