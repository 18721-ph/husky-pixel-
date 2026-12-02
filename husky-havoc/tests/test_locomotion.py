import json,time,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from husky_havoc.app import Companion
from husky_havoc.model import Area,Surface
from husky_havoc.turning import Phase,TurningController,TurnParameters
from husky_havoc.locomotion_lab import TurnSimulation,scenarios
from husky_havoc.animation import Library
from husky_havoc.dynamic_surface import Platform
ROOT=Path(__file__).resolve().parents[1]

class TurningTests(unittest.TestCase):
    def test_selected_matrix_constraints(self):
        library=Library(ROOT/'assets/manifest.json')
        for scenario in scenarios():
            with self.subTest(scenario=scenario):
                result=TurnSimulation(library,'G',scenario).run().metrics()
                self.assertEqual(result['completed'],1)
                self.assertLessEqual(result['boundary_penetration'],.5)
                self.assertEqual(result['unintended_reversals'],0)
                self.assertEqual(result['ground_anchor_displacement'],0)

    def test_selected_parameters_match_production(self):
        from dataclasses import asdict
        selection=json.loads((ROOT/'reports/locomotion-research/parameter-selection.json').read_text())
        self.assertEqual(asdict(TurnParameters()),selection['parameters'])

    def test_requests_do_not_restart_active_turn(self):
        core=TurningController(); core.request(-1)
        x,v,f=300,95,1
        for i in range(250):
            core.request(-1)
            m=core.step(x,v,f,95,50,700,128,1/120,'trot',3)
            x,v,f=m.x,m.velocity,m.facing
            if core.completed: break
        self.assertEqual(core.turns,1); self.assertEqual(f,-1)
        self.assertTrue(core.completed)

    def test_emergency_clamp_is_reported(self):
        core=TurningController()
        result=core.step(699,440,1,440,50,700,128,1/120,'sprint',0)
        self.assertTrue(result.emergency); self.assertGreater(result.penetration,0)
        self.assertEqual(result.x,700); self.assertEqual(result.velocity,0)

class RuntimeTurningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]); cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.c=Companion(self.app,ROOT/'reports/locomotion-research/test-settings.json',seed=47)
        c=self.c
        for timer in (c.timer,c.environment_timer,c.cursor_timer,c.desktop.timer): timer.stop()
        c.behaviour.next_at=1e9; c.desktop.controller.next_mischief=c.desktop.controller.next_window=1e9
        c.desktop.inbox.pending.clear(); c.settings.edges='bottom'; c.settings.cursor=False
        c.area=Area(0,0,800,600); c.pet.size=128; c.pet.x=630; c.pet.y=600
        c.physics.surfaces.ground=600; c.settings.speed=1; c.pet.facing=1

    def tearDown(self): self.c.shutdown()

    def advance(self,seconds):
        for _ in range(round(seconds*60)):
            self.c.last=time.perf_counter()-1/60; self.c.tick()

    def start_turn(self):
        c=self.c; c.start_action('trot',True); c.pet.vx=95; c.request_direction(-1)
        self.advance(.1); self.assertTrue(c.motion.busy)

    def test_grounded_turn_preserves_heading_until_stopped(self):
        c=self.c; self.start_turn(); positions=[]
        for i in range(180):
            self.advance(1/60); positions.append(c.pet.x)
            if c.pet.vx>2: self.assertEqual(c.pet.facing,1)
            self.assertEqual(c.pet.y,600)
        self.assertEqual(c.pet.facing,-1); self.assertLess(c.pet.vx,-90)
        self.assertEqual(c.motion.core.turns,1); self.assertLess(max(positions),745)

    def test_click_is_deferred_during_turn(self):
        self.start_turn(); c=self.c; c.interactions.request('double')
        self.assertIsNotNone(c.interactions.pending)
        self.advance(6); self.assertIsNone(c.interactions.pending)
        self.assertFalse(c.motion.busy); self.assertEqual(c.pet.surface,Surface.BOTTOM)

    def test_network_is_deferred_and_eventually_consumed(self):
        self.start_turn(); c=self.c; c.desktop.post('network-lost')
        self.assertTrue(c.desktop.inbox.pending)
        self.advance(.3); self.assertTrue(c.desktop.inbox.pending)
        self.advance(5); self.assertFalse(c.desktop.inbox.pending)

    def test_vertical_surface_cancels_and_recovers(self):
        self.start_turn(); c=self.c; c.start_action('climb',True)
        self.assertFalse(c.motion.busy); self.assertIn(c.pet.surface,(Surface.LEFT,Surface.RIGHT))
        self.advance(.2); self.assertFalse(c.motion.busy)
        c.reset_position(); self.assertEqual(c.pet.surface,Surface.BOTTOM)

    def test_taskbar_moves_without_restarting_horizontal_turn(self):
        self.start_turn(); c=self.c
        for y in (580,560,600,570):
            c.physics.surfaces.ground=y; self.advance(.1)
            self.assertEqual(c.pet.y,y); self.assertEqual(c.motion.core.turns,1)
        self.advance(2); self.assertEqual(c.pet.facing,-1)

    def test_support_disappears_during_turn(self):
        c=self.c; c.physics.surfaces.platforms=[Platform(8,400,760,400)]
        c.physics.surfaces.support=8; c.pet.y=400; self.start_turn()
        c.physics.surfaces.platforms=[]; self.advance(.2)
        self.assertFalse(c.motion.busy); self.assertEqual(c.pet.surface,Surface.AIR)
        self.advance(3); self.assertEqual(c.pet.surface,Surface.BOTTOM)

    def test_moving_window_carries_ground_anchor_without_horizontal_restart(self):
        c=self.c; c.physics.surfaces.platforms=[Platform(8,400,760,400)]
        c.physics.surfaces.support=8; c.pet.y=400; self.start_turn()
        before=c.pet.x; c.physics.surfaces.platforms=[Platform(8,410,770,385)]
        c.physics.surfaces.follow(c.pet,c.area)
        self.assertAlmostEqual(c.pet.x,before+10); self.assertEqual(c.pet.y,385)
        self.advance(.2); self.assertEqual(c.motion.core.turns,1)

    def test_fullscreen_freezes_then_resumes_without_restart(self):
        self.start_turn(); c=self.c; c.suppressed=True
        before=(c.pet.x,c.pet.vx,c.motion.core.elapsed)
        self.advance(2); self.assertEqual(before,(c.pet.x,c.pet.vx,c.motion.core.elapsed))
        c.suppressed=False; self.advance(2); self.assertEqual(c.motion.core.turns,1)
        self.assertFalse(c.motion.busy)

    def test_studio_can_compare_all_candidates(self):
        from husky_havoc.locomotion_studio import LocomotionDialog
        dialog=LocomotionDialog(self.c.library,self.c.renderer)
        for i in range(7):
            dialog.selectors[1].setCurrentIndex(i); dialog.step()
            self.assertEqual(dialog.canvas.runs[1].mode,'ABCDEFG'[i])
        dialog.close()

    def test_opt_in_monitor_roaming_survives_predictive_turn(self):
        from types import SimpleNamespace
        c=self.c; c.settings.roaming=True; c.pet.x=700
        c.start_action('trot',True); c.pet.vx=95
        with patch.object(c.monitors,'names',return_value=['first','second']), patch.object(c.monitors,'screen',return_value=SimpleNamespace(name=lambda:'first')), patch.object(c.monitors,'area',return_value=Area(800,0,800,600)):
            self.advance(2)
        self.assertEqual(c.settings.monitor,'second'); self.assertGreaterEqual(c.pet.x,800)

if __name__=='__main__': unittest.main()
