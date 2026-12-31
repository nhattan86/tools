"""Vector artwork drawn at device resolution."""

from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import (
    QColor,
    QPainter,
    QLinearGradient,
    QRadialGradient,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

ACCENTS = ["#55ddcb", "#9cafff", "#ffac88", "#f2ce70"]


def fill(p, bounds, light):
    p.fillRect(bounds, QColor("#e9f0f5" if light else "#0c1321"))
    for x, y, col in [(0.8, 0.04, "#1c9aab"), (0.19, 0.76, "#6257c5")]:
        g = QRadialGradient(
            bounds.width() * x, bounds.height() * y, bounds.width() * 0.62
        )
        c = QColor(col)
        c.setAlpha(48 if light else 82)
        g.setColorAt(0, c)
        c.setAlpha(0)
        g.setColorAt(1, c)
        p.fillRect(bounds, g)


def artwork(group, size=96):
    pic = QPixmap(size * 2, size * 2)
    pic.setDevicePixelRatio(2)
    pic.fill(Qt.transparent)
    p = QPainter(pic)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 100, size / 100)
    color = QColor(ACCENTS[group])
    for layer in range(3):
        p.save()
        p.translate(50, 65 - layer * 15)
        p.scale(1, 0.56)
        p.rotate(45)
        g = QLinearGradient(-28, -28, 28, 28)
        g.setColorAt(0, color.lighter(140))
        g.setColorAt(0.58, color)
        g.setColorAt(1, color.darker(210))
        p.setOpacity(0.37 + 0.26 * layer)
        p.setPen(QPen(QColor("#e2ffff"), 1.5))
        p.setBrush(g)
        p.drawRoundedRect(QRectF(-31, -31, 62, 62), 10, 10)
        p.restore()
    p.end()
    return pic


class Canvas(QWidget):
    changed = Signal()

    def __init__(self, hint, selectable):
        super().__init__()
        self.hint = hint
        self.selectable = selectable
        self.image = QPixmap()
        self.regions = []
        self.anchor = None
        self.rect_image = QRectF()
        self.setMinimumSize(330, 230)
        if selectable:
            self.setCursor(Qt.CrossCursor)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.image.isNull():
            p.setPen(QColor("#7e99aa"))
            p.drawText(self.rect(), Qt.AlignCenter, self.hint)
        else:
            size = self.image.size().scaled(self.size(), Qt.KeepAspectRatio)
            r = QRectF(0, 0, size.width(), size.height())
            r.moveCenter(QRectF(self.rect()).center())
            self.rect_image = r
            p.drawPixmap(r, self.image, QRectF(self.image.rect()))
            for x, y, w, h in self.regions:
                p.setBrush(QColor(40, 225, 202, 65))
                p.setPen(QPen(QColor("#48ebd4"), 2))
                p.drawRect(
                    QRectF(
                        r.x() + x * r.width(),
                        r.y() + y * r.height(),
                        w * r.width(),
                        h * r.height(),
                    )
                )
        p.end()

    def mousePressEvent(self, event):
        if self.selectable and self.rect_image.contains(event.position()):
            self.anchor = event.position()
            self.regions.append((0, 0, 0, 0))

    def mouseMoveEvent(self, event):
        if self.anchor is None:
            return
        r = self.rect_image
        box = QRectF(self.anchor, event.position()).normalized().intersected(r)
        self.regions[-1] = (
            (box.x() - r.x()) / r.width(),
            (box.y() - r.y()) / r.height(),
            box.width() / r.width(),
            box.height() / r.height(),
        )
        self.update()

    def mouseReleaseEvent(self, event):
        if self.anchor is not None:
            self.mouseMoveEvent(event)
            self.anchor = None
            if min(self.regions[-1][2:]) < 0.003:
                self.regions.pop()
            self.changed.emit()
            self.update()
