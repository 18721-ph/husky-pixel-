import hashlib
import json
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from husky_havoc.app import Companion
from husky_havoc.gestures import Gestures
from husky_havoc.model import Surface
from husky_havoc.settings import Settings, load, save
from husky_havoc.ui import SettingsDialog, InteractionSettingsDialog

ROOT = Path(__file__).resolve().parents[1]


class GestureTests(unittest.TestCase):
    def test_single_double_triple_exclusive(self):
        for count, expected in ((1, "single"), (2, "double"), (3, "triple")):
            g = Gestures(.4); events = []
            for i in range(count):
                g.press(i * .12, (30, 40))
                events += g.release(i * .12 + .04, (30, 40))
                events += g.advance(i * .12 + .05, (30, 40))
            events += g.advance(1, (30, 40))
            self.assertEqual(events, [expected])

    def test_hold_release_never_clicks(self):
        g = Gestures(); g.press(1, (0, 0))
        self.assertEqual(g.advance(1.34, (10, 0)), [])
        self.assertEqual(g.advance(1.36, (10, 0)), ["hold"])
        self.assertEqual(g.advance(1.5, (50, 20)), [])
        self.assertEqual(g.release(1.6, (50, 20)), ["release"])
        self.assertEqual(g.advance(2.5, (50, 20)), [])

    def test_fast_swipe_is_not_pet_and_hover_strokes_are(self):
        g = Gestures(); events = []
        for i, x in enumerate([20, 40, 20, 40, 20, 40, 20, 40]):
            events += g.advance(1 + i * .2, (x, 40), True, True)
        self.assertIn("pet", events)
        g = Gestures(); events = []
        for i, x in enumerate([0, 200, 0, 200, 0, 200]):
            events += g.advance(1 + i * .05, (x, 40), True, True)
        self.assertNotIn("pet", events)

    def test_ghost_and_wrong_body_region_do_not_pet(self):
        for hit, zone in ((False, True), (True, False)):
            g = Gestures(); events = []
            for i in range(15): events += g.advance(1 + i * .2, (20 + i % 2 * 20, 40), hit, zone)
            self.assertNotIn("pet", events)

    def test_drag_disabled_keeps_hold_off(self):
        g = Gestures(); g.press(1, (0, 0))
        self.assertNotIn("hold", g.advance(2, (0, 0), dragging=False))

    def test_release_between_timer_samples_respects_hold_and_swipe(self):
        g = Gestures(); g.press(1, (0, 0))
        self.assertEqual(g.release(1.36, (0, 0)), ["hold", "release"])
        self.assertEqual(g.advance(2, (0, 0)), [])
        g.press(3, (0, 0)); self.assertEqual(g.release(3.05, (80, 0)), [])
        self.assertEqual(g.advance(4, (80, 0)), [])

    def test_spaced_clicks_do_not_merge_when_poll_is_late(self):
        g = Gestures(); g.press(1, (0, 0)); g.release(1.05, (0, 0))
        self.assertEqual(g.press(1.6, (0, 0)), ["single"])
        g.release(1.65, (0, 0)); self.assertEqual(g.advance(2.2, (0, 0)), ["single"])


class InteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.c = Companion(self.app, ROOT / "validation/upgrade/test-settings.json", seed=7)
        self.c.timer.stop(); self.c.environment_timer.stop(); self.c.cursor_timer.stop()
        self.c.settings.interaction = True; self.c.overlay.set_interactive(True)
        self.c.settings.dragging = True  # Exercise optional pickup; 0.3 defaults intentionally disable it.
        self.c.desktop.timer.stop(); self.c.desktop.controller.paused = True
        self.c.settings.edges = "bottom"
        self.c.behaviour.next_at = 1e9

    def tearDown(self): self.c.shutdown()

    def advance(self, seconds):
        for _ in range(round(seconds * 60)):
            self.c.last = time.perf_counter() - 1 / 60; self.c.tick()

    def test_clicks_sleep_and_stunt_recovery(self):
        c = self.c
        c.start_action("sleep", True); c.interactions.request("single"); self.advance(.1)
        self.assertNotEqual(c.pet.action, "sleep")  # Single click now clears promptly, even from sleep.
        self.assertEqual(c.cognition.move_reason, 'single-click')
        self.advance(3)
        c.interactions.request("double"); self.advance(5)
        self.assertEqual(c.pet.surface, Surface.BOTTOM)
        self.assertFalse(c.interactions.busy)
        c.interactions.request("triple"); self.advance(12)
        self.assertEqual(c.pet.surface, Surface.BOTTOM)
        self.assertFalse(c.interactions.busy)

    def test_queue_is_bounded_and_land_not_interrupted(self):
        c = self.c; c.start_action("backflip", True)
        for _ in range(1000): c.interactions.request("triple")
        self.assertIsNotNone(c.interactions.pending)
        self.assertLessEqual(len(c.interactions.steps), 4)
        self.advance(15)
        self.assertFalse(c.interactions.busy)
        c.start_action("land", True); c.interactions.request("double"); c.interactions.advance(.1)
        self.assertEqual(c.pet.action, "land")
        self.advance(5); self.assertEqual(c.pet.surface, Surface.BOTTOM)

    def test_held_offset_release_and_mode_cancel(self):
        c = self.c; origin = (c.pet.x - 12, c.pet.y - 40)
        c.interactions.press(origin, 1)
        c.interactions.sample(origin, True, True, 1.36)
        self.assertTrue(c.dragging)
        c.interactions.sample((origin[0] + 60, origin[1] - 100), True, True, 1.5)
        self.assertAlmostEqual(c.pet.x, origin[0] + 72)
        self.assertAlmostEqual(c.pet.y, origin[1] - 60)
        c.interactions.release((origin[0] + 60, origin[1] - 100), 1.6)
        self.assertFalse(c.dragging); self.advance(3)
        self.assertEqual(c.pet.surface, Surface.BOTTOM)
        c.interactions.press(origin, 3); c.interactions.sample(origin, True, True, 3.36)
        c.interactions.cancel(); self.assertFalse(c.dragging)

    def test_ghost_ignores_clicks_and_pet(self):
        c = self.c; c.settings.interaction = False
        for event in ("single", "double", "triple", "hold", "pet"): c.interactions.request(event)
        self.assertFalse(c.interactions.busy)
        self.assertEqual(c.pet.action, "idle")

    def test_capture_loss_releases_hold_but_keeps_completed_click(self):
        c = self.c; point = (c.pet.x, c.pet.y - 40)
        c.interactions.press(point, 1); c.interactions.sample(point, True, True, 1.36)
        self.assertTrue(c.dragging)
        c.cancel_pointer_capture(); self.assertFalse(c.dragging)
        self.advance(3)
        c.interactions.press(point, 5); c.interactions.release(point, 5.05)
        c.cancel_pointer_capture(); self.assertEqual(c.interactions.gestures.clicks, 1)

    def test_proximity_cooldown_and_velocity_triggered_chase(self):
        c = self.c; i = c.interactions
        with patch.object(i.rng, "random", return_value=0):
            point = (c.pet.x + 50, c.pet.y - 40)
            i.sample(point, False, False, 1)
            self.assertTrue(i.busy)
            deadline = i.cooldowns["proximity"]
            i.cancel(); i.sample(point, False, False, 1.1)
            self.assertFalse(i.busy)
            self.assertEqual(i.cooldowns["proximity"], deadline)
            i.cooldowns.clear()
            i.sample((point[0] + 20, point[1]), False, False, 1.2)
            self.assertIsNotNone(i.chase_origin)
            self.assertGreater(i.chase_until, c.clock)

    def test_pet_sleep_and_relationship(self):
        c = self.c; c.start_action("sleep", True); c.interactions.request("pet")
        self.assertEqual(c.pet.action, "sleep")
        c.start_action("idle", True); before = c.personality.happiness
        c.interactions.request("pet"); self.advance(.1)
        self.assertEqual(c.pet.action, "sit")
        self.assertGreater(c.personality.happiness, before)
        self.assertGreater(c.interactions.relationship.trust, .5)

    def test_chase_is_bounded(self):
        c = self.c
        c.interactions.chase_origin = (c.pet.x, c.pet.y)
        c.interactions.chase_until = c.clock + 2.5
        c.interactions.pointer = (c.pet.x + 800, c.pet.y)
        start = c.pet.x; c.start_action("trot")
        self.advance(5)
        self.assertIsNone(c.interactions.chase_origin)
        self.assertLess(abs(c.pet.x - start), c.pet.size * 2 + 20)
        self.assertEqual(c.pet.action, "idle")

    def test_alpha_matches_painted_frame_including_mirror_and_size(self):
        c = self.c
        for size in (64, 128, 256):
            c.pet.size = size
            for facing in (-1, 1):
                c.pet.facing = facing
                self.assertFalse(c.overlay.alpha_hit(0, 0))
                self.assertFalse(c.overlay.alpha_hit(0, 24))
                image = c.renderer.pixmap(c.controller.frame.path, size, facing).toImage()
                found = False
                for y in range(0, size, 4):
                    for x in range(0, size, 4):
                        self.assertEqual(c.overlay.alpha_hit(x, y + 24), image.pixelColor(x, y).alpha() > 0)
                        found |= c.overlay.alpha_hit(x, y + 24)
                self.assertTrue(found)

    def test_qt_click_events_reach_gesture_controller(self):
        c = self.c; point = None
        for y in range(24, c.overlay.height()):
            for x in range(c.overlay.width()):
                if c.overlay.alpha_hit(x, y): point = QPoint(x, y); break
            if point: break
        QTest.mouseClick(c.overlay, Qt.MouseButton.LeftButton, pos=point)
        self.assertEqual(c.interactions.gestures.clicks, 1)
        QTest.mouseDClick(c.overlay, Qt.MouseButton.LeftButton, pos=point)
        QTest.mouseRelease(c.overlay, Qt.MouseButton.LeftButton, pos=point)
        self.assertEqual(c.interactions.gestures.clicks, 2)

    def test_settings_roundtrip_and_main_dialog_preserves_new_preferences(self):
        s = Settings(interaction=False, cursor_sensitivity=180, petting_sensitivity=70, chasing=False, dragging=False, click_stunts=False)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"; save(s, path); self.assertEqual(load(path), s)
        main = SettingsDialog(s, self.c.monitors)
        self.assertEqual(main.settings(), s)
        interaction = InteractionSettingsDialog(s)
        self.assertEqual(interaction.settings(), s)
        main.close(); interaction.close()

    def test_frozen_assets_and_engines_unchanged(self):
        baseline = json.loads((ROOT / "validation/upgrade/visual-baseline.json").read_text())
        for name, expected in baseline.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected, name)


if __name__ == "__main__": unittest.main()
