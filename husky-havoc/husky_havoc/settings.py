import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from .personality import PRESETS


@dataclass
class Settings:
    size: int = 128
    activity: int = 65
    stunts: int = 80
    speed: float = 1.0
    personality: str = "Chaotic Husky"
    cursor: bool = True
    interaction: bool = True
    cursor_sensitivity: int = 60
    petting_sensitivity: int = 60
    chasing: bool = True
    dragging: bool = False
    click_stunts: bool = True
    interaction_frequency: int = 65
    monitor: str = "primary"
    roaming: bool = False
    edges: str = "all"
    fullscreen: str = "hide"
    quiet: bool = True
    sound: bool = False
    startup: bool = False
    schema: int = 3
    dynamic_taskbar: bool = True
    desktop_mischief: bool = True
    virtual_icon_carrying: bool = True
    recycle_bin_comedy: bool = True
    internet_watchdog: bool = True
    battery_guardian: bool = True
    window_exploration: bool = True
    usb_reactions: bool = True
    idle_reactions: bool = True
    environment_frequency: int = 50
    semantic_avoidance: bool = True
    icon_parkour: bool = False  # Retained for old settings files; unsupported paths removed.
    organization_enabled: bool = True
    organization_probability: int = 50
    organization_daily_limit: int = 1
    organization_times: str = '11:00,18:00'
    organization_grace_minutes: int = 15
    organization_strategy: str = 'grouped'

    def validated(self):
        for key, low, high in (("size", 64, 256), ("activity", 0, 100), ("stunts", 0, 100),
                              ("cursor_sensitivity", 50, 200), ("petting_sensitivity", 50, 200),
                              ("interaction_frequency", 0, 100), ("environment_frequency", 0, 100),
                              ('organization_probability',0,100),('organization_daily_limit',1,2),('organization_grace_minutes',0,60)):
            value = getattr(self, key)
            if type(value) is not int:
                value = getattr(Settings(), key)
            setattr(self, key, max(low, min(high, value)))
        if type(self.speed) not in (float, int) or not .25 <= self.speed <= 2:
            self.speed = 1.0
        for key in ("cursor", "interaction", "roaming", "quiet", "sound", "startup", "chasing", "dragging", "click_stunts", "dynamic_taskbar", "desktop_mischief", "virtual_icon_carrying", "recycle_bin_comedy", "internet_watchdog", "battery_guardian", "window_exploration", "usb_reactions", "idle_reactions"):
            if type(getattr(self, key)) is not bool:
                setattr(self, key, getattr(Settings(), key))
        if self.personality not in PRESETS:
            self.personality = "Chaotic Husky"
        if self.edges not in ("all", "bottom"):
            self.edges = "all"
        if self.fullscreen not in ("hide", "pause", "continue"):
            self.fullscreen = "hide"
        if not isinstance(self.monitor, str):
            self.monitor = "primary"
        for key in ('semantic_avoidance','icon_parkour','organization_enabled'):
            if type(getattr(self,key)) is not bool:setattr(self,key,getattr(Settings(),key))
        import re
        if self.organization_strategy not in ('grouped','uniform','edge','random'):self.organization_strategy='grouped'
        if not isinstance(self.organization_times,str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d(?:,(?:[01]\d|2[0-3]):[0-5]\d)?',self.organization_times):
            self.organization_times='11:00,18:00'
        return self


def default_path():
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "HuskyHavoc" / "settings.json"


def load(path=None):
    path = path or default_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Expected settings object")
        if data.get("schema") != 3:
            data.update(schema=3, dragging=False, sound=False, cursor=True, chasing=True,
                        click_stunts=True, cursor_sensitivity=60, petting_sensitivity=60)
        names = {f.name for f in fields(Settings)}
        return Settings(**{k: v for k, v in data.items() if k in names}).validated()
    except (OSError, ValueError, TypeError):
        return Settings()


def save(settings, path=None):
    path = path or default_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(asdict(settings.validated()), indent=2), encoding="utf-8")
    os.replace(temp, path)
