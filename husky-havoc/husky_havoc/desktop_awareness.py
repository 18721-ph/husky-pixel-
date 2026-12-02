"""Read-only observation orchestration; geometry is cheap, Shell/UIA work is isolated."""
import queue
import threading
import time
from datetime import datetime
from dataclasses import replace
from PySide6.QtCore import QTimer
from .desktop_environment import DesktopEnvironment, logical_rect
from .desktop_icon_locator import discover
from .dynamic_surface import Platform, taskbar_floor
from .network_monitor import NetworkEnvironmentMonitor, Connectivity, read_connectivity
from .power_monitor import PowerMonitor, read_power
from .system_event_router import EventInbox, SystemEventRouter, idle_seconds
from .virtual_prop_renderer import VirtualProp
from .environment_behavior_controller import EnvironmentBehaviorController
from .model import Area, Surface


class ObserverWorker:
    def __init__(self):
        self.requests=queue.Queue(maxsize=1); self.results=queue.Queue(maxsize=1)
        self.busy=False; self.closed=False
        self.child=None
        self.thread=threading.Thread(target=self.run,daemon=True,name='Husky read-only observer')
        self.thread.start()

    def run(self):
        while True:
            task=self.requests.get()
            if task is None: return
            kind,args=task
            try: result=discover(*args,process_callback=self.set_child) if kind=='icons' else read_connectivity()
            except Exception: result=([],{},'unavailable') if kind=='icons' else Connectivity.UNKNOWN
            if not self.closed: self.results.put((kind,result))

    def submit(self,kind,args=()):
        if self.busy or self.closed: return False
        self.busy=True; self.requests.put_nowait((kind,args)); return True

    def receive(self):
        try: result=self.results.get_nowait(); self.busy=False; return result
        except queue.Empty: return None

    def close(self):
        self.closed=True
        if self.child and self.child.poll() is None:
            try: self.child.terminate()
            except OSError: pass
        try: self.requests.put_nowait(None)
        except queue.Full: pass

    def set_child(self, child):
        self.child=child
        if self.closed and child and child.poll() is None:
            try: child.terminate()
            except OSError: pass


class DesktopAwareness:
    def __init__(self,c):
        self.c=c; self.native=DesktopEnvironment(int(c.overlay.winId()))
        self.network=NetworkEnvironmentMonitor(); self.power=PowerMonitor(); self.inbox=EventInbox()
        self.prop=VirtualProp(); self.worker=ObserverWorker()
        self.icons=[]; self.targets={}; self.metadata_status='not-yet-observed'; self.metadata_at=0
        self.locked=False; self.screen_on=True; self.was_idle=False; self.desktop_was_visible=False
        self.previous_ground=None; self.native_monitor=None
        self.last_network=Connectivity.UNKNOWN; self.next_network=0; self.next_icons=0
        self.next_scan=0; self.next_status=0; self.last_outage=0
        self.day_period=datetime.now().hour//6
        self.transition_until=0
        self.controller=EnvironmentBehaviorController(c,self)
        self.router=SystemEventRouter(c.app,int(c.overlay.winId()),self.native_event)
        self.native.scan(); self.refresh_monitor()
        self.timer=QTimer(); self.timer.timeout.connect(self.observe); self.timer.start(250)
        self.apply_geometry()

    def refresh_monitor(self):
        self.screen=self.c.monitors.screen(self.c.settings.monitor)
        self.native_monitor=self.native.monitor_rect(self.screen)

    def area(self):
        if not self.c.settings.dynamic_taskbar: return self.c.monitors.area(self.c.settings.monitor)
        g=self.screen.geometry()
        return Area(g.x(),g.y(),g.width(),g.height())

    def apply_geometry(self):
        c=self.c
        self.native.taskbars=self.native.read_taskbars()
        bars=[replace(b,rect=logical_rect(b.rect,self.native_monitor,self.screen)) for b in self.native.taskbars]
        c.area=self.area()
        ground=taskbar_floor(c.area,bars) if c.settings.dynamic_taskbar else c.area.y+c.area.height
        if self.previous_ground is not None and abs(ground-self.previous_ground)>2:
            self.post('taskbar-change')
            self.transition_until=time.monotonic()+1
        self.previous_ground=ground
        surfaces=c.physics.surfaces
        surfaces.ground=ground
        platforms=[]
        if c.settings.window_exploration and not self.locked and not c.suppressed and not self.controller.paused:
            for window in self.native.windows:
                r=logical_rect(window.rect,self.native_monitor,self.screen)
                if not (c.area.y+c.pet.height<r.top<ground-5): continue
                left=max(r.left+16,c.area.x+c.pet.half_width)
                right=min(r.right-16,c.area.x+c.area.width-c.pet.half_width)
                # Never walk over a surface hidden behind an earlier (higher Z-order) window.
                occluded=any(w.rect.left<window.rect.right and w.rect.right>window.rect.left and
                             w.rect.top<=window.rect.top<w.rect.bottom for w in self.native.windows[:self.native.windows.index(window)])
                if right-left>c.pet.size and not occluded: platforms.append(Platform(window.handle,left,right,r.top))
        surfaces.platforms=platforms
        if not c.dragging and not self.controller.position_owned and not (hasattr(c,'cognition') and c.cognition.owns_position) and not (hasattr(c,'organization') and c.organization.owns_position):
            before=c.pet.surface; surfaces.follow(c.pet,c.area)
            if before==Surface.BOTTOM and c.pet.surface==Surface.AIR: c.start_action('fall',True)
        c.overlay.input_guard=self.input_allowed
        if c.pet.surface==Surface.BOTTOM: c.overlay.place()

    def input_allowed(self,x,y):
        # Leave all monitor activation edges and native taskbar pixels unobstructed.
        a=self.c.area
        if x<a.x+3 or x>=a.x+a.width-3 or y<a.y+3 or y>=a.y+a.height-3: return False
        for b in self.native.taskbars:
            if logical_rect(b.rect,self.native_monitor,self.screen).contains(x,y): return False
        for window in self.native.windows:
            r=logical_rect(window.rect,self.native_monitor,self.screen)
            if r.left<=x<r.right and r.top<=y<r.top+32: return False
        return True

    def post(self,name):
        c=self.c
        enabled=(c.settings.internet_watchdog if name.startswith('network-') else
                 c.settings.battery_guardian if name.startswith(('battery-','charger-')) else
                 c.settings.usb_reactions if name=='device-change' else
                 c.settings.idle_reactions if name in ('user-return','unlock','desktop-visible','time-period') else True)
        if enabled and not self.controller.paused and c.settings.environment_frequency>0:
            self.inbox.post(name,c.clock,180 if name=='network-lost' else 30)

    def native_event(self,name):
        if name in ('screen-off','screen-on'):
            self.screen_on=name=='screen-on';self.controller.cancel();self.prop.hide();self.c.environment();return
        if name=='focus-change':
            if hasattr(self.c,'cognition'):
                self.c.cognition.next_probe=0;self.c.cognition.status='focus-changed'
            return
        if name=='lock':
            self.locked=True; self.controller.cancel(); self.c.interactions.cancel(); self.prop.hide(); self.c.environment()
        elif name=='unlock':
            self.locked=False; self.next_scan=0; self.c.last=time.perf_counter(); self.c.environment(); self.post(name)
        elif name in ('display-change','geometry-change'):
            self.next_scan=0
            self.transition_until=time.monotonic()+1
            if hasattr(self,'timer') and self.timer.interval()!=33: self.timer.setInterval(33)
            if name=='display-change': self.refresh_monitor(); self.post(name)
        elif name=='power-change': self.next_status=0
        else: self.post(name)

    def observe(self):
        if self.locked: return
        now=time.monotonic(); c=self.c
        if now>=self.next_scan:
            previous_shells=tuple(self.native.shell_handles)
            self.native.scan(); self.next_scan=now+(0.25 if self.controller.busy or c.physics.surfaces.support else 1)
            if previous_shells!=tuple(self.native.shell_handles):
                self.icons=[]; self.targets={}; self.next_icons=0
                if self.controller.kind=='mischief': self.controller.cancel()
            if self.native.desktop_visible and not self.desktop_was_visible: self.next_icons=0; self.post('desktop-visible')
            self.desktop_was_visible=self.native.desktop_visible
        result=self.worker.receive()
        if result:
            kind,data=result
            if kind=='icons': self.icons,self.targets,self.metadata_status=data; self.metadata_at=now
            else: self.last_network=data
        if now>=self.next_network and c.settings.internet_watchdog:
            if self.worker.submit('network'): self.next_network=now+5
        elif now>=self.next_icons and (c.settings.desktop_mischief or c.settings.internet_watchdog or c.settings.battery_guardian):
            shells=self.native.shell_handles if self.native.desktop_visible and c.settings.desktop_mischief else []
            bars=[b.handle for b in self.native.taskbars]
            if (shells or bars) and self.worker.submit('icons',(shells,bars)): self.next_icons=now+(3 if self.controller.kind=='mischief' else 30)
        if c.settings.internet_watchdog:
            event=self.network.update(self.last_network,now)
            if event: self.post(event)
            if self.network.state in (Connectivity.DISCONNECTED,Connectivity.LOCAL) and now-self.last_outage>180:
                self.last_outage=now; self.post('network-lost')
        if now>=self.next_status:
            self.next_status=now+5
            for event in self.power.update(read_power()): self.post(event)
            idle=idle_seconds()
            if idle is not None:
                if self.was_idle and idle<3: self.post('user-return')
                self.was_idle=idle>120
            period=datetime.now().hour//6
            if period!=self.day_period: self.day_period=period; self.post('time-period')
        if self.controller.kind=='mischief' and not self.targets_valid(self.controller.targets): self.controller.cancel()
        self.apply_geometry()
        # Track transitions promptly, including sleeping; otherwise use 4 Hz geometry polling.
        moving=now<self.transition_until
        self.timer.setInterval(33 if moving and not c.hidden and not c.suppressed else 250)

    def visible_icons(self):
        if time.monotonic()-self.metadata_at>40: return []
        return [i for i in self.icons if self.native.exposed(i.rect) and self.native_monitor.contains((i.rect.left+i.rect.right)/2,(i.rect.top+i.rect.bottom)/2)]

    def targets_valid(self,targets):
        visible={i.key:i for i in self.visible_icons()}
        return bool(targets) and all(i.key in visible and visible[i.key].rect==i.rect for i in targets)

    def icon_point(self,icon):
        r=logical_rect(icon.rect,self.native_monitor,self.screen)
        return ((r.left+r.right)/2,r.bottom)

    def notification_target(self,kind):
        if not kind or time.monotonic()-self.metadata_at>40: return None
        rect=self.targets.get(kind)
        if rect and any(b.rect.overlaps(rect) for b in self.native.taskbars):
            return (logical_rect(rect,self.native_monitor,self.screen).left+logical_rect(rect,self.native_monitor,self.screen).right)/2
        return None

    def close(self):
        self.timer.stop(); self.router.close(); self.controller.cancel(); self.prop.close(); self.worker.close()
