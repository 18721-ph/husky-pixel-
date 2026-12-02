import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass


@dataclass(frozen=True)
class PowerStatus:
    present: bool = False
    percent: int | None = None
    plugged: bool | None = None


def read_power():
    class Status(C.Structure):
        _fields_ = [('ac', W.BYTE), ('flags', W.BYTE), ('percent', W.BYTE), ('save', W.BYTE),
                    ('life', W.DWORD), ('full', W.DWORD)]
    status = Status()
    if not C.WinDLL('kernel32').GetSystemPowerStatus(C.byref(status)): return PowerStatus()
    return PowerStatus(status.flags != 255 and not status.flags & 128,
                       status.percent if status.percent <= 100 else None,
                       bool(status.ac) if status.ac in (0, 1) else None)


class PowerMonitor:
    def __init__(self):
        self.previous = None
        self.critical = False

    def update(self, status):
        old, self.previous = self.previous, status
        self.critical = bool(status.present and status.percent is not None and status.percent < 10 and status.plugged is False)
        if not status.present: return []
        events = []
        if old and old.plugged is not None and status.plugged is not None and old.plugged != status.plugged:
            events.append('charger-connected' if status.plugged else 'charger-disconnected')
        if status.percent is not None:
            prior = old.percent if old and old.percent is not None else 101
            if status.plugged is False:
                if status.percent < 10 <= prior: events.append('battery-critical')
                elif status.percent < 20 <= prior: events.append('battery-low')
            if old and status.percent == 100 and prior < 100: events.append('battery-full')
        return events
