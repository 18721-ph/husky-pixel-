"""OS connectivity only: no probes, adapters, SSIDs or connection metadata."""
import ctypes as C
import uuid
from enum import Enum


class Connectivity(str, Enum):
    UNKNOWN = 'unknown'
    DISCONNECTED = 'disconnected'
    LOCAL = 'local-only'
    INTERNET = 'internet'


def classify(flags):
    if flags is None: return Connectivity.UNKNOWN
    if flags & 0x440: return Connectivity.INTERNET
    return Connectivity.LOCAL if flags else Connectivity.DISCONNECTED


def read_connectivity():
    """INetworkListManager::GetConnectivity; COM apartment owned by calling worker."""
    ole = C.OleDLL('ole32')
    try: initialized = ole.CoInitializeEx(None, 0) >= 0
    except OSError: initialized = False  # Existing STA is usable; never uninitialize another owner.
    pointer = C.c_void_p()
    def guid(s): return (C.c_ubyte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)
    try:
        clsid = guid('DCB00C01-570F-4A9B-8D69-199FDBA5723B')
        iid = guid('DCB00000-570F-4A9B-8D69-199FDBA5723B')
        ole.CoCreateInstance(C.byref(clsid), None, 1, C.byref(iid), C.byref(pointer))
        table = C.cast(pointer, C.POINTER(C.POINTER(C.c_void_p))).contents
        flags = C.c_int()
        result = C.WINFUNCTYPE(C.c_long, C.c_void_p, C.POINTER(C.c_int))(table[13])(pointer, C.byref(flags))
        return classify(flags.value if result >= 0 else None)
    except (OSError, ValueError): return Connectivity.UNKNOWN
    finally:
        if pointer:
            table = C.cast(pointer, C.POINTER(C.POINTER(C.c_void_p))).contents
            C.WINFUNCTYPE(C.c_ulong, C.c_void_p)(table[2])(pointer)
        if initialized: ole.CoUninitialize()


class NetworkEnvironmentMonitor:
    def __init__(self, debounce=8):
        self.state = Connectivity.UNKNOWN
        self.candidate = Connectivity.UNKNOWN
        self.since = 0
        self.debounce = debounce

    def update(self, observed, now):
        if observed != self.candidate:
            self.candidate, self.since = observed, now
        if observed == Connectivity.UNKNOWN: return None
        if now-self.since < self.debounce or observed == self.state: return None
        previous, self.state = self.state, observed
        if observed == Connectivity.INTERNET:
            return 'network-restored' if previous not in (Connectivity.UNKNOWN, Connectivity.INTERNET) else None
        return 'network-lost'
