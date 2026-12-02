import os
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from husky_havoc.app import Companion
from husky_havoc.model import Surface

ROOT = Path(__file__).resolve().parents[1]


class RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.companion = Companion(self.app, ROOT / "validation" / "test-settings.json", 2)
        self.companion.timer.stop(); self.companion.environment_timer.stop()
        self.companion.behaviour.next_at = 1e9

    def tearDown(self):
        self.companion.shutdown()

    def advance(self, seconds):
        for _ in range(round(seconds * 60)):
            self.companion.last = time.perf_counter() - 1 / 60
            self.companion.tick()

    def test_jump_backflip_and_drag_recover(self):
        c = self.companion
        for action in ("jump", "backflip"):
            c.reset_position(); c.start_action(action, True)
            self.advance(3)
            self.assertEqual(c.pet.surface, Surface.BOTTOM, action)
            self.assertEqual(c.pet.action, "idle", action)
        c.drag(c.area.x - 1000, c.area.y - 1000); c.release(); self.advance(4)
        self.assertEqual(c.pet.surface, Surface.BOTTOM)
        left, right, top, bottom = c.physics.bounds(c.pet, c.area)
        self.assertTrue(left <= c.pet.x <= right)
        self.assertEqual(c.pet.y, bottom)

    def test_climb_hang_fall_recovery(self):
        c = self.companion
        c.start_action("climb", True); self.advance(16)
        self.assertEqual(c.pet.surface, Surface.BOTTOM)
        self.assertNotEqual(c.pet.action, "climb")

    def test_fullscreen_and_pause_do_not_advance(self):
        c = self.companion
        with patch("husky_havoc.app.foreground_fullscreen", return_value=True):
            c.environment()
        self.assertTrue(c.suppressed); self.assertFalse(c.overlay.isVisible())
        before = c.clock; self.advance(2); self.assertEqual(c.clock, before)
        with patch("husky_havoc.app.foreground_fullscreen", return_value=False):
            c.environment()
        self.assertFalse(c.suppressed); self.assertTrue(c.overlay.isVisible())
        self.advance(1); self.assertGreater(c.clock, before)


if __name__ == "__main__":
    unittest.main()
