"""Графический слой отфильтрованного разреза с дешёвой шторкой."""

from PySide6.QtCore import QRectF
import pyqtgraph as pg


class WipeImageItem(pg.ImageItem):
    """Полное RGBA-изображение с обрезкой без копирования массива."""

    def __init__(self, *args, **kwargs):
        """Инициализирует объект и его состояние, затем настраивает базовый класс или рабочие параметры."""
        super().__init__(*args, **kwargs)
        self._wipe_split = 0
        self._wipe_height = 0

    def set_wipe_split(self, split, height):
        """Задаёт положение и высоту области шторки и перерисовывает изображение только при изменении."""
        split = max(0, int(split))
        height = max(0, int(height))
        if split == self._wipe_split and height == self._wipe_height:
            return
        self._wipe_split = split
        self._wipe_height = height
        self.update()

    def paint(self, painter, option, widget=None):
        """Ограничивает отрисовку изображения прямоугольником шторки, сохраняя состояние QPainter."""
        painter.save()
        painter.setClipRect(QRectF(0.0, 0.0, float(self._wipe_split), float(self._wipe_height)))
        try:
            super().paint(painter, option, widget)
        finally:
            painter.restore()
