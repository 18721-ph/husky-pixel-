from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPixmap


class SpriteRenderer:
    def __init__(self, library):
        self.library = library
        self.cache = {}

    def pixmap(self, path, size, facing):
        key = path, size, facing
        if key not in self.cache:
            pix = QPixmap(str(self.library.root / path))
            if pix.isNull():
                raise ValueError(f"Cannot decode sprite: {path}")
            pix = pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.FastTransformation)
            if facing < 0:
                pix = QPixmap.fromImage(pix.toImage().mirrored(True, False))
            if len(self.cache) >= 240:
                self.cache.clear()
            self.cache[key] = pix
        return self.cache[key]

    def paint(self, painter, frame, size, facing, offset=0):
        painter.setRenderHint(painter.RenderHint.SmoothPixmapTransform, False)
        painter.drawPixmap(QRect(0, offset, size, size), self.pixmap(frame.path, size, facing))
