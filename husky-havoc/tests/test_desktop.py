import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication
from husky_havoc.model import Area, Character, Surface
from husky_havoc.physics import Physics
from husky_havoc.dynamic_surface import Platform, taskbar_floor
from husky_havoc.desktop_environment import Rect, Taskbar, logical_rect
from husky_havoc.network_monitor import Connectivity as N, NetworkEnvironmentMonitor, classify
from husky_havoc.power_monitor import PowerMonitor, PowerStatus
from husky_havoc.system_event_router import EventInbox
from husky_havoc.settings import Settings, load, save
from husky_havoc.desktop_icon_locator import DesktopIcon
from husky_havoc.environment_behavior_controller import Stage
from husky_havoc.app import Companion
from husky_havoc.ui import DesktopSettingsDialog

ROOT=Path(__file__).resolve().parents[1]


class SurfaceTests(unittest.TestCase):
    def setUp(self):
        self.area=Area(0,0,1366,768); self.pet=Character(x=500,y=768)
        self.p=Physics()

    def test_repeated_taskbar_motion_preserves_pose_and_paws(self):
        for action in ('walk','sleep','sit'):
            self.pet.action=action
            for _ in range(10):
                for y in (768,760,748,720,700,720,748,760,768):
                    self.p.surfaces.ground=y; self.p.surfaces.follow(self.pet,self.area)
                    self.assertEqual(self.pet.y,y); self.assertEqual(self.pet.action,action)
                    self.assertEqual(self.pet.surface,Surface.BOTTOM)

    def test_airborne_not_attached_when_ground_moves(self):
        self.p.jump(self.pet); self.pet.y=650
        self.p.surfaces.ground=710; self.p.surfaces.follow(self.pet,self.area)
        self.assertEqual(self.pet.y,650); self.assertEqual(self.pet.surface,Surface.AIR)
        self.p.surfaces.ground=768
        for _ in range(300): self.p.step(self.pet,self.area,1/120)
        self.assertEqual(self.pet.y,768); self.assertEqual(self.pet.surface,Surface.BOTTOM)

    def test_landing_uses_current_platform_and_no_below_screen(self):
        self.pet.surface=Surface.AIR; self.pet.y=650; self.pet.vy=200
        self.p.surfaces.ground=710
        for _ in range(100): self.p.step(self.pet,self.area,1/120)
        self.assertEqual(self.pet.y,710)
        self.p.surfaces.ground=768
        self.p.surfaces.follow(self.pet,self.area); self.assertEqual(self.pet.y,768)

    def test_window_move_minimize_and_edge_departure(self):
        self.p.surfaces.platforms=[Platform(10,200,700,500)]; self.p.surfaces.support=10
        self.p.surfaces.follow(self.pet,self.area); self.assertEqual(self.pet.y,500)
        self.p.surfaces.platforms=[Platform(10,200,700,480)]
        self.p.surfaces.follow(self.pet,self.area); self.assertEqual(self.pet.y,480)
        self.p.surfaces.platforms=[]; self.p.surfaces.follow(self.pet,self.area)
        self.assertEqual(self.pet.surface,Surface.AIR)
        self.pet.surface=Surface.BOTTOM; self.p.surfaces.support=10
        self.p.surfaces.platforms=[Platform(10,200,300,480)]
        self.p.surfaces.follow(self.pet,self.area); self.assertEqual(self.pet.surface,Surface.AIR)

    def test_airborne_crossing_window_top_lands(self):
        self.pet.surface=Surface.AIR; self.pet.y=480; self.pet.vy=200
        self.p.surfaces.platforms=[Platform(10,200,700,500)]
        for _ in range(50): self.p.step(self.pet,self.area,1/120)
        self.assertEqual(self.p.surfaces.support,10); self.assertEqual(self.pet.y,500)

    def test_taskbar_geometry_height_hidden_secondary(self):
        for top,expected in ((720,720),(700,700),(767,768),(768,768),(800,768)):
            self.assertEqual(taskbar_floor(self.area,[Taskbar(1,Rect(0,top,1366,max(768,top+48)),3,True)]),expected)
        self.assertEqual(taskbar_floor(self.area,[Taskbar(2,Rect(1366,720,2700,768),3,True)]),768)
        self.assertEqual(taskbar_floor(self.area,[]),768)

    def test_mixed_dpi_and_negative_monitor_origin(self):
        screen=SimpleNamespace(geometry=lambda:QRect(-1920,0,1280,720),devicePixelRatio=lambda:1.5)
        r=logical_rect(Rect(-1920,1020,0,1080),Rect(-1920,0,0,1080),screen)
        self.assertEqual(r,Rect(-1920,680,-640,720))


class EventTests(unittest.TestCase):
    def test_network_protocols_classified_from_os_bits(self):
        for flags,expected in ((None,N.UNKNOWN),(0,N.DISCONNECTED),(0x20,N.LOCAL),(0x400,N.INTERNET),(0x40,N.INTERNET),(0x120,N.LOCAL),(0x440,N.INTERNET)):
            self.assertEqual(classify(flags),expected)

    def test_network_debounce_restore_unknown_and_repeat(self):
        n=NetworkEnvironmentMonitor()
        self.assertIsNone(n.update(N.INTERNET,0)); self.assertIsNone(n.update(N.INTERNET,9))
        self.assertIsNone(n.update(N.LOCAL,10)); self.assertIsNone(n.update(N.INTERNET,12))
        self.assertIsNone(n.update(N.DISCONNECTED,15))
        self.assertEqual(n.update(N.DISCONNECTED,24),'network-lost')
        self.assertIsNone(n.update(N.DISCONNECTED,40)); self.assertIsNone(n.update(N.UNKNOWN,41))
        self.assertIsNone(n.update(N.INTERNET,42)); self.assertEqual(n.update(N.INTERNET,51),'network-restored')

    def test_power_thresholds_charger_full_and_no_battery(self):
        p=PowerMonitor()
        self.assertEqual(p.update(PowerStatus()),[])
        self.assertEqual(p.update(PowerStatus(True,19,False)),['battery-low'])
        self.assertEqual(p.update(PowerStatus(True,18,False)),[])
        self.assertEqual(p.update(PowerStatus(True,9,False)),['battery-critical']); self.assertTrue(p.critical)
        self.assertEqual(p.update(PowerStatus(True,9,True)),['charger-connected']); self.assertFalse(p.critical)
        self.assertEqual(p.update(PowerStatus(True,100,True)),['battery-full'])
        self.assertEqual(p.update(PowerStatus(True,99,False)),['charger-disconnected'])
        self.assertEqual(p.update(PowerStatus(True,None,None)),[])

    def test_bounded_coalesced_expiring_prioritized_events(self):
        q=EventInbox()
        for i in range(100): q.post('device-change',i/10)
        self.assertEqual(len(q.pending),1)
        q.post('battery-critical',10); self.assertEqual(q.pop(11),'battery-critical')
        self.assertIsNone(q.pop(50))
        for i in range(30): q.post(str(i),100)
        self.assertEqual(len(q.pending),12)

    def test_approved_defaults_migrate_once_and_preserve_later_choice(self):
        s=Settings(); self.assertFalse(s.dragging); self.assertFalse(s.sound); self.assertEqual(s.cursor_sensitivity,60)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'prefs.json'; p.write_text(json.dumps({'dragging':True,'sound':True,'interaction':False}))
            migrated=load(p); self.assertFalse(migrated.dragging); self.assertFalse(migrated.sound); self.assertFalse(migrated.interaction)
            migrated.dragging=True; migrated.sound=True; save(migrated,p)
            self.assertTrue(load(p).dragging); self.assertTrue(load(p).sound)


class EnvironmentIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]); cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.c=Companion(self.app,ROOT/'validation/desktop/test-settings.json',seed=12)
        for t in (self.c.timer,self.c.environment_timer,self.c.cursor_timer,self.c.desktop.timer): t.stop()
        self.c.behaviour.next_at=1e9; self.c.desktop.inbox.pending.clear()
        self.c.settings.edges='bottom'; self.c.start_action('idle',True)
        self.c.desktop.controller.next_mischief=self.c.desktop.controller.next_window=1e9

    def tearDown(self): self.c.shutdown()

    def advance(self,seconds):
        for _ in range(round(seconds*60)):
            self.c.last=time.perf_counter()-1/60; self.c.tick()

    def test_sleep_taskbar_motion_does_not_restart_animation(self):
        c=self.c; c.start_action('sleep',True); c.controller.advance(.3)
        before=(c.controller.index,c.pet.action)
        for y in (740,720,768,700):
            c.physics.surfaces.ground=y; c.physics.surfaces.follow(c.pet,c.area)
            self.assertEqual((c.controller.index,c.pet.action),before)
            self.assertEqual(c.pet.y,y)

    def test_desktop_settings_roundtrip(self):
        dialog=DesktopSettingsDialog(self.c.settings); self.assertEqual(dialog.settings(),self.c.settings); dialog.close()

    def test_virtual_carry_sequence_cleans_up_and_preserves_targets(self):
        c=self.c; s=c.desktop; e=s.controller
        png=(ROOT/'assets/icon.png').read_bytes()
        x,y=c.pet.x,c.pet.y
        icons=[DesktopIcon('shortcut',Rect(x-10,y-40,x+10,y),False,png),DesktopIcon('recycle',Rect(x+30,y-40,x+50,y),True)]
        original=tuple(icons)
        with patch.object(s,'visible_icons',return_value=icons),patch.object(s,'targets_valid',return_value=True),patch.object(s,'icon_point',side_effect=lambda i:((i.rect.left+i.rect.right)/2,i.rect.bottom)):
            e.mischief(); saw_prop=False
            for _ in range(1500):
                c.last=time.perf_counter()-1/60; c.tick(); saw_prop |= e.carrying
                if not e.busy: break
            self.assertTrue(saw_prop); self.assertFalse(e.busy); self.assertFalse(s.prop.isVisible())
            self.assertEqual(tuple(icons),original)

    def test_application_open_aborts_icon_sequence(self):
        e=self.c.desktop.controller
        e.begin([Stage('walk',target=(100,300))],'mischief',[object()])
        with patch.object(self.c.desktop,'targets_valid',return_value=False): e.advance(.016)
        self.assertFalse(e.busy); self.assertFalse(self.c.desktop.prop.isVisible())
    def test_icon_mischief_cannot_walk_through_air(self):
        c=self.c;e=c.desktop.controller;before=(c.pet.x,c.pet.y)
        e.begin([Stage('walk',target=(c.pet.x+100,c.pet.y-200))],'mischief')
        self.assertFalse(e.busy);self.assertFalse(e.position_owned)
        self.assertEqual((c.pet.x,c.pet.y),before)
        icon=DesktopIcon('high',Rect(100,100,140,140),False)
        with patch.object(c.desktop,'visible_icons',return_value=[icon]):e.mischief()
        self.assertFalse(e.busy)

    def test_pause_direct_input_and_hidden_abort(self):
        e=self.c.desktop.controller
        e.begin([Stage('peek',5)],'event'); self.c.pause_desktop(True); self.assertFalse(e.busy)
        self.c.pause_desktop(False); e.begin([Stage('peek',5)],'event')
        self.c.pointer_press(self.c.pet.x,self.c.pet.y-40); self.assertFalse(e.busy)
        self.c.interactions.cancel(); e.begin([Stage('peek',5)],'event')
        self.c.hidden=True; e.advance(.01); self.assertFalse(e.busy)

    def test_critical_power_suppresses_autonomous_activity(self):
        self.c.desktop.power.critical=True; self.c.desktop.controller.advance(.1)
        self.assertEqual(self.c.pet.action,'sit'); self.assertGreater(self.c.behaviour.next_at,self.c.clock)

    def test_disabled_features_do_not_queue_reactions(self):
        c=self.c; c.settings.internet_watchdog=c.settings.battery_guardian=c.settings.usb_reactions=c.settings.idle_reactions=False
        for name in ('network-lost','battery-low','device-change','user-return'): c.desktop.post(name)
        self.assertFalse(c.desktop.inbox.pending)

    def test_activation_edge_is_clickthrough_without_changing_alpha(self):
        c=self.c; self.assertFalse(c.desktop.input_allowed(c.area.x+1,c.pet.y))
        self.assertFalse(c.desktop.input_allowed(c.pet.x,c.area.y+c.area.height-1))

    def test_invisible_desktop_never_produces_icon_targets(self):
        self.c.desktop.native.desktop_visible=False
        self.assertEqual(self.c.desktop.visible_icons(),[])

    def test_virtual_prop_does_not_occlude_its_own_desktop_target(self):
        from husky_havoc.windows import user32
        native=self.c.desktop.native; native.desktop_visible=True; native.windows=[]
        handle=int(self.c.desktop.prop.winId())
        with patch.object(user32,'WindowFromPoint',return_value=handle):
            self.assertTrue(native.exposed(Rect(100,100,140,140)))


if __name__=='__main__': unittest.main()
