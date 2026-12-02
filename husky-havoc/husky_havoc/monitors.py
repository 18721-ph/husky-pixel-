from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QGuiApplication
from .model import Area


class Monitors(QObject):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.connected = set()
        app = QGuiApplication.instance()
        app.screenAdded.connect(self.refresh)
        app.screenRemoved.connect(self.refresh)
        self.refresh()

    def refresh(self, *_):
        screens = QGuiApplication.screens()
        for screen in screens:
            if screen not in self.connected:
                screen.availableGeometryChanged.connect(self.changed)
                screen.geometryChanged.connect(self.changed)
                screen.logicalDotsPerInchChanged.connect(self.changed)
        self.connected = set(screens)
        self.changed.emit()

    def screen(self, name):
        return next((s for s in QGuiApplication.screens() if s.name() == name), QGuiApplication.primaryScreen())

    def area(self, name):
        rect = self.screen(name).availableGeometry()
        return Area(rect.x(), rect.y(), rect.width(), rect.height())

    def names(self):
        return [s.name() for s in QGuiApplication.screens()]
