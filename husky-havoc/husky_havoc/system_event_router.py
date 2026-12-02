"""Bounded coalescing event inbox; native notifications never perform behavior inline."""
import ctypes as C
from ctypes import wintypes as W
from collections import OrderedDict
from PySide6.QtCore import QAbstractNativeEventFilter


class EventInbox:
    def __init__(self):
        self.pending = OrderedDict()
        self.last = {}

    def post(self, name, now, cooldown=30):
        if now-self.last.get(name, -1e9) < cooldown: return
        self.last[name] = now
        self.pending[name] = now+30
        while len(self.pending) > 12: self.pending.popitem(last=False)

    def pop(self, now):
        priority={'battery-critical':0,'battery-low':1,'network-lost':2,'network-restored':2}
        self.pending=OrderedDict(sorted(self.pending.items(),key=lambda item:priority.get(item[0],5)))
        while self.pending:
            name, expires = self.pending.popitem(last=False)
            if expires >= now: return name


class SystemEventRouter(QAbstractNativeEventFilter):
    def __init__(self, app, handle, callback):
        super().__init__()
        self.app, self.handle, self.callback = app, handle, callback
        self.wts = C.WinDLL('wtsapi32')
        self.wts.WTSRegisterSessionNotification.argtypes = [W.HWND, W.DWORD]
        self.wts.WTSUnRegisterSessionNotification.argtypes = [W.HWND]
        self.registered = bool(self.wts.WTSRegisterSessionNotification(handle, 0))
        self.user=C.WinDLL('user32')
        import uuid
        self.display_guid=(C.c_ubyte*16).from_buffer_copy(uuid.UUID('6fe69556-704a-47a0-8f24-c28d936fda47').bytes_le)
        self.user.RegisterPowerSettingNotification.argtypes=[W.HANDLE,C.c_void_p,W.DWORD]
        self.user.RegisterPowerSettingNotification.restype=W.HANDLE
        self.user.UnregisterPowerSettingNotification.argtypes=[W.HANDLE]
        self.power_notification=self.user.RegisterPowerSettingNotification(handle,C.byref(self.display_guid),0)
        event_type=C.WINFUNCTYPE(None,W.HANDLE,W.DWORD,W.HWND,W.LONG,W.LONG,W.DWORD,W.DWORD)
        self.win_event=event_type(self.geometry_event)
        self.user.SetWinEventHook.argtypes=[W.DWORD,W.DWORD,W.HMODULE,event_type,W.DWORD,W.DWORD,W.DWORD]
        self.user.SetWinEventHook.restype=W.HANDLE
        self.user.UnhookWinEvent.argtypes=[W.HANDLE]
        self.hooks=[self.user.SetWinEventHook(0x8000,0x800B,None,self.win_event,0,0,2),
                    self.user.SetWinEventHook(3,3,None,self.win_event,0,0,2)]
        app.installNativeEventFilter(self)

    def geometry_event(self, hook, event, handle, object_id, child_id, thread, timestamp):
        if event==0x8005:self.callback('focus-change')
        if event==3 or (object_id==0 and child_id==0 and event in (0x8001,0x8002,0x8003,0x800B)):
            self.callback('geometry-change')

    def nativeEventFilter(self, event_type, message):
        msg = W.MSG.from_address(int(message))
        if int(msg.hWnd or 0) != self.handle: return False, 0
        if msg.message == 0x2B1:
            if msg.wParam in (7, 8): self.callback('lock' if msg.wParam == 7 else 'unlock')
        elif msg.message == 0x219 and msg.wParam in (0x8000, 0x8004): self.callback('device-change')
        elif msg.message == 0x218:
            if msg.wParam==0x8013 and msg.lParam:
                address=int(msg.lParam)
                if C.string_at(address,16)==bytes(self.display_guid) and W.DWORD.from_address(address+16).value==4:
                    self.callback('screen-on' if W.DWORD.from_address(address+20).value==1 else 'screen-off')
            self.callback('power-change')
        elif msg.message == 0x7E: self.callback('display-change')
        elif msg.message == 0x1A: self.callback('geometry-change')
        return False, 0

    def close(self):
        self.app.removeNativeEventFilter(self)
        if self.power_notification:self.user.UnregisterPowerSettingNotification(self.power_notification)
        for hook in self.hooks:
            if hook: self.user.UnhookWinEvent(hook)
        if self.registered: self.wts.WTSUnRegisterSessionNotification(self.handle)


def idle_seconds():
    class LASTINPUT(C.Structure):
        _fields_ = [('size', W.UINT), ('tick', W.DWORD)]
    data = LASTINPUT(); data.size = C.sizeof(data)
    if not C.WinDLL('user32').GetLastInputInfo(C.byref(data)): return None
    kernel = C.WinDLL('kernel32'); kernel.GetTickCount.restype = W.DWORD
    return ((kernel.GetTickCount()-data.tick) & 0xffffffff)/1000
