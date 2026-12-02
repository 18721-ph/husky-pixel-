import ctypes
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import QWidget
from .windows import overlay_styles, IS_WINDOWS
from .model import Surface


class Overlay(QWidget):
    dragged = Signal(float, float)
    released = Signal()
    petted = Signal()
    pointer_pressed = Signal(float, float)
    pointer_released = Signal(float, float)
    context_requested = Signal(float, float)
    capture_lost = Signal()

    def __init__(self, renderer, controller, pet):
        flags = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool |
                 Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.renderer, self.controller, self.pet = renderer, controller, pet
        self.interactive = False
        self.input_guard = None
        self.pose_facing = None
        self.hit_image = None
        self.hit_key = None
        self.setMouseTracking(True)
        self.drag_start = None
        self.effect = ""
        self.resize(pet.size, pet.size + 24)

    def set_interactive(self, value):
        self.interactive = value
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not value)
        overlay_styles(int(self.winId()), value)

    def showEvent(self, event):
        super().showEvent(event)
        overlay_styles(int(self.winId()), self.interactive)

    def place(self):
        frame = self.controller.frame
        anchor_x, anchor_y = frame.anchor
        facing=self.pose_facing if self.pose_facing is not None else (-self.pet.facing if self.controller.clip.name=='turn' else self.pet.facing)
        if facing < 0:
            anchor_x = 256 - anchor_x
        size = self.pet.size
        self.resize(size, size + 24)
        anchor_y_desktop = self.pet.y - self.pet.height if self.pet.surface == Surface.TOP else self.pet.y
        self.move(round(self.pet.x - anchor_x / 256 * size),
                  round(anchor_y_desktop - anchor_y / 256 * size - 24))

    def paintEvent(self, event):
        painter = QPainter(self)
        facing = self.pose_facing if self.pose_facing is not None else (-self.pet.facing if self.controller.clip.name == "turn" else self.pet.facing)
        self.renderer.paint(painter, self.controller.frame, self.pet.size, facing, 24)
        if self.effect:
            painter.setPen(QColor("#9ee7ff"))
            painter.drawText(0, 0, self.width(), 24, Qt.AlignmentFlag.AlignCenter, self.effect)

    def mousePressEvent(self, event):
        if not self.interactive or not self.input_hit(event.position().x(), event.position().y()):
            event.ignore(); return
        point = event.globalPosition()
        if event.button() == Qt.MouseButton.LeftButton:
            self.pointer_pressed.emit(point.x(), point.y())
        elif event.button() == Qt.MouseButton.RightButton:
            self.context_requested.emit(point.x(), point.y())

    def mouseDoubleClickEvent(self, event):
        # Count releases ourselves; Qt's double-click event replaces the second press.
        self.mousePressEvent(event)

    def mouseMoveEvent(self, event):
        event.accept()  # Hover and velocity are sampled without a global hook.

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            point = event.globalPosition()
            self.pointer_released.emit(point.x(), point.y())

    def alpha_hit(self, x, y):
        """Sample exactly the scaled/mirrored frame that is painted, excluding effects."""
        x, y = int(x), int(y) - 24
        if not (0 <= x < self.pet.size and 0 <= y < self.pet.size): return False
        facing = self.pose_facing if self.pose_facing is not None else (-self.pet.facing if self.controller.clip.name == "turn" else self.pet.facing)
        key = self.controller.frame.path, self.pet.size, facing
        if self.hit_key != key:
            self.hit_image = self.renderer.pixmap(*key).toImage()
            self.hit_key = key
        return self.hit_image.pixelColor(x, y).alpha() > 0

    def input_hit(self, x, y):
        return (not self.input_guard or self.input_guard(self.x()+x,self.y()+y)) and self.alpha_hit(x,y)

    def nativeEvent(self, event_type, message):
        if IS_WINDOWS:
            from ctypes import wintypes
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x21:  # WM_MOUSEACTIVATE
                return True, 3  # MA_NOACTIVATE
            if msg.message in (0x1f, 0x215):  # WM_CANCELMODE / WM_CAPTURECHANGED
                self.capture_lost.emit()
            if msg.message == 0x84:  # WM_NCHITTEST, physical screen -> logical client
                from .windows import user32
                point = wintypes.POINT(ctypes.c_short(msg.lParam & 0xffff).value,
                                       ctypes.c_short((msg.lParam >> 16) & 0xffff).value)
                user32.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
                user32.ScreenToClient(int(self.winId()), ctypes.byref(point))
                ratio = self.devicePixelRatioF()
                return True, 1 if self.interactive and self.input_hit(point.x / ratio, point.y / ratio) else -1
        return super().nativeEvent(event_type, message)
