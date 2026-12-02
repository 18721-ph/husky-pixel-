import unittest
from pathlib import Path
from PySide6.QtWidgets import QApplication, QWidget
from husky_havoc.app import Companion
from husky_havoc.windows import window_fullscreen


class PersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_maximized_is_not_fullscreen_and_real_fullscreen_is(self):
        overlay = QWidget(); overlay.show()
        ordinary = QWidget(); ordinary.showMaximized(); self.app.processEvents()
        self.assertFalse(window_fullscreen(int(ordinary.winId()), int(overlay.winId())))
        ordinary.showFullScreen(); self.app.processEvents()
        self.assertTrue(window_fullscreen(int(ordinary.winId()), int(overlay.winId())))
        ordinary.showMinimized(); self.app.processEvents()
        self.assertFalse(window_fullscreen(int(ordinary.winId()), int(overlay.winId())))
        ordinary.close(); overlay.close()

    def test_auxiliary_close_retains_overlay_and_timer(self):
        c = Companion(self.app, Path(__file__).resolve().parents[1] / "validation/upgrade/test-settings.json")
        try:
            c.open_preview(); c.dialogs[0].close(); self.app.processEvents()
            self.assertTrue(c.overlay.isWindow())
            self.assertIsNone(c.overlay.parent())
            self.assertTrue(c.overlay.isVisible())
            self.assertTrue(c.timer.isActive())
            self.assertFalse(self.app.quitOnLastWindowClosed())
        finally:
            c.shutdown()
