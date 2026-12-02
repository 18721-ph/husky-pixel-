"""A separate, always click-through overlay; original sprite renderer is untouched."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QWidget
from .windows import overlay_styles


class VirtualProp(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.image = QPixmap()
        self.resize(32,32)

    def set_icon(self, png, size=32):
        if not self.image.loadFromData(png, 'PNG'): return False
        self.resize(size,size); self.update(); return True

    def follow(self, pet):
        # Fixed mouth approximation outside the original sprite, scaled with its size.
        self.move(round(pet.x+pet.facing*pet.size*.31-self.width()/2), round(pet.y-pet.size*.55))
        if not self.isVisible(): self.show(); overlay_styles(int(self.winId()), False)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.image)
