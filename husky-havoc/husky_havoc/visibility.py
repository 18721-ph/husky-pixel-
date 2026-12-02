"""Explicit visibility policy and bounded native repair, never activating windows."""
import ctypes as C
import time
from ctypes import wintypes as W
from .windows import user32,overlay_styles


class VisibilityGuard:
    def __init__(self,c):
        self.c=c; self.reason=None; self.last_repair=0; self.temporary_until=0
        user32.IsWindow.argtypes=[W.HWND]
        user32.SetWindowPos.argtypes=[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT]
        self.dwm=C.WinDLL('dwmapi'); self.dwm.DwmGetWindowAttribute.argtypes=[W.HWND,W.DWORD,C.c_void_p,W.DWORD]

    def temporary_hide(self,seconds=10):
        self.temporary_until=time.monotonic()+seconds; self.reconcile(False)

    def reconcile(self,fullscreen):
        c=self.c; now=time.monotonic()
        restricted=fullscreen and (c.settings.quiet or c.settings.fullscreen!='continue')
        locked=hasattr(c,'desktop') and (c.desktop.locked or not c.desktop.screen_on)
        avoidance=hasattr(c,'cognition') and c.cognition.hidden
        c.suppressed=restricted or locked
        reason=('user-hidden' if c.hidden else 'session-locked' if locked else
                'temporary-hide' if now<self.temporary_until else
                'fullscreen-hidden' if restricted and (c.settings.quiet or c.settings.fullscreen=='hide') else
                'protected-region-clearance' if avoidance else
                'fullscreen-paused' if restricted else 'visible')
        hide=reason not in ('visible','fullscreen-paused')
        if reason!=self.reason:
            c.log.info('visibility reason=%s',reason); self.reason=reason
        handle=int(c.overlay.winId())
        if not user32.IsWindow(handle) and now-self.last_repair>2:
            self.last_repair=now; c.log.warning('visibility reason=invalid-native-handle recovery=recreate')
            c.overlay.destroy(); c.overlay.create(); handle=int(c.overlay.winId())
            if hasattr(c,'desktop'):
                from .system_event_router import SystemEventRouter
                c.desktop.router.close(); c.desktop.router=SystemEventRouter(c.app,handle,c.desktop.native_event)
                c.desktop.native.own_handle=handle
        if hide:
            if c.overlay.isVisible(): c.overlay.hide()
            return
        cloaked=W.DWORD()
        if self.dwm.DwmGetWindowAttribute(handle,14,C.byref(cloaked),4)==0 and cloaked.value:
            # Shell/virtual-desktop hiding is intentional OS policy. Never fight it.
            if self.reason!='shell-cloaked': c.log.info('visibility reason=shell-cloaked recovery=defer')
            self.reason='shell-cloaked'; return
        if not c.overlay.isVisible() or not user32.IsWindowVisible(handle):
            c.log.warning('visibility reason=unexpected-hidden recovery=show-without-activation')
            c.overlay.show(); c.overlay.place()
        if not user32.GetWindowLongPtrW(handle,-20)&8 and now-self.last_repair>1:
            self.last_repair=now
            overlay_styles(handle,c.settings.interaction)
            user32.SetWindowPos(handle,W.HWND(-1),0,0,0,0,0x0013|0x0200)
            c.log.info('visibility reason=lost-topmost recovery=noactivate')
