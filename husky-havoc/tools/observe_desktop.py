"""Native observations plus an explicitly synthetic moving native-window platform."""
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget
from husky_havoc.app import Companion
from husky_havoc.desktop_environment import logical_rect
from husky_havoc.dynamic_surface import taskbar_floor
from husky_havoc.desktop_icon_locator import discover
from husky_havoc.network_monitor import read_connectivity
from husky_havoc.power_monitor import read_power

app=QApplication([]); app.setQuitOnLastWindowClosed(False)
c=Companion(app,ROOT/'validation/desktop/observation-settings.json')
for timer in (c.timer,c.environment_timer,c.cursor_timer,c.desktop.timer): timer.stop()
n=c.desktop.native
report={'actual_read_only_observations':{'foreground_available':n.foreground_available,
    'taskbar_count':len(n.taskbars),'shell_window_count':len(n.shell_handles),
    'application_window_count':len(n.windows),'desktop_visible':n.desktop_visible,
    'network':read_connectivity().value,'power':asdict(read_power()),
    'monitors':len(app.screens()),'dpi_ratios':[s.devicePixelRatio() for s in app.screens()]},
    'physical_tests':{'Explorer_close':'not performed','taskbar_auto_hide':'not accessible in tool desktop',
    'network_disconnect_or_VPN_change':'not performed','battery_change':'not performed',
    'lock_unlock':'not performed','Explorer_restart':'not performed'}}
icons,targets,status=discover(n.shell_handles,[b.handle for b in n.taskbars])
report['shell_uia']={'status':status,'shortcut_count':sum(not i.recycle for i in icons),
                    'recycle_bin_found':any(i.recycle for i in icons),'notification_targets':list(targets)}
platform=QWidget(None,Qt.WindowType.FramelessWindowHint|Qt.WindowType.Tool|Qt.WindowType.WindowDoesNotAcceptFocus)
platform.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
g=app.primaryScreen().geometry(); rows=[]
try:
    for action in ('walk','sleep','sit'):
        c.start_action(action,True); c.controller.advance(.25)
        frame=c.controller.index
        for offset in (0,8,16,32,48,64,48,32,16,8,0)*3:
            platform.setGeometry(g.x(),g.y()+g.height()-offset,g.width(),max(1,offset))
            platform.show(); app.processEvents()
            bars=[replace(b,rect=logical_rect(b.rect,c.desktop.native_monitor,c.desktop.screen))
                  for b in n.read_taskbars([int(platform.winId())])]
            floor=taskbar_floor(c.area,bars)
            c.physics.surfaces.ground=floor; c.physics.surfaces.follow(c.pet,c.area); c.overlay.place()
            expected=g.y()+g.height()-offset
            rows.append({'action':action,'offset':offset,'paw_y':c.pet.y,'expected_y':expected,
                         'aligned':abs(c.pet.y-expected)<=1,'animation_unchanged':c.controller.index==frame and c.pet.action==action})
    report['synthetic_native_platform']={'description':'Our own frameless native test window, not Explorer taskbar or physical user testing.',
        'samples':len(rows),'all_aligned':all(r['aligned'] for r in rows),
        'animations_preserved':all(r['animation_unchanged'] for r in rows),'rows':rows}
finally: platform.close(); c.shutdown()
output=ROOT/'validation/desktop/observations.json'; output.write_text(json.dumps(report,indent=2))
print(json.dumps({k:v if k!='synthetic_native_platform' else {a:b for a,b in v.items() if a!='rows'} for k,v in report.items()},indent=2))
assert report['synthetic_native_platform']['all_aligned'] and report['synthetic_native_platform']['animations_preserved']
