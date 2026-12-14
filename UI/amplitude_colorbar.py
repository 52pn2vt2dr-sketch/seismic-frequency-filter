"""Общая интерактивная цветовая шкала для двух сейсмограмм.

Используется штатное поведение pyqtgraph ColorBarItem: автоматическая
разметка оси и встроенное перетаскивание верхней/нижней границ. Это
восстанавливает механику прежней версии без дополнительного пересчёта
перемещения мыши и без привязки к процентилю контрастности.
"""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import QVBoxLayout


class AmplitudeColorbarController:
    """Создаёт одну ColorBarItem, управляющую обеими сейсмограммами."""

    def __init__(self, host, images, color_map, initial_levels=(-1.0, 1.0)):
        self.host = host
        self.images = tuple(images)
        self._updating = False
        self._step_reference = max(
            abs(float(initial_levels[0])), abs(float(initial_levels[1])),
            np.finfo(float).eps,
        )

        layout = host.layout()
        if layout is None:
            layout = QVBoxLayout(host)
            layout.setContentsMargins(0, 0, 0, 0)

        self.graphics = pg.GraphicsLayoutWidget(host)
        self.graphics.setMinimumWidth(78)
        self.graphics.setMaximumWidth(110)
        layout.addWidget(self.graphics)

        self.colorbar = pg.ColorBarItem(
            values=initial_levels,
            colorMap=color_map,
            label="Амплитуда",
            interactive=True,
        )
        self.graphics.addItem(self.colorbar)

        # В прежней реализации один ColorBarItem был напрямую связан
        # сразу с обоими ImageItem. Оставляем именно этот механизм.
        self.colorbar.setImageItem(list(self.images))
        self.colorbar.sigLevelsChanged.connect(self._on_levels_changed)
        self.set_levels(initial_levels, update_colorbar=True)

    @property
    def step(self) -> float:
        """Шаг штатного интерактивного регулятора не квантуется вручную."""
        return max(self._step_reference * 0.001, np.finfo(float).eps)

    def set_step_reference(self, data) -> None:
        """Сохраняет опорную амплитуду исходной записи для совместимости."""
        arr = np.asarray(data, dtype=float)
        finite = np.abs(arr[np.isfinite(arr)])
        if finite.size:
            reference = float(finite.max())
            if reference > 0 and np.isfinite(reference):
                self._step_reference = reference

    def _read_levels(self):
        levels = getattr(self.colorbar, "levels", None)
        if callable(levels):
            levels = levels()
        if levels is None:
            levels = getattr(self.colorbar, "values", None)
            if callable(levels):
                levels = levels()
        if levels is None:
            return None
        return tuple(map(float, levels))

    def _on_levels_changed(self, *_):
        if self._updating:
            return
        levels = self._read_levels()
        if levels is None:
            return
        low, high = sorted(levels)
        if not np.isfinite(low) or not np.isfinite(high) or high <= low:
            return

        self._updating = True
        try:
            # ColorBarItem сам обновляет привязанные изображения; этот цикл
            # оставлен как страховка для версий pyqtgraph с иной реализацией.
            for image in self.images:
                image.setLevels((low, high))
        finally:
            self._updating = False

    def set_levels(self, levels, update_colorbar=True):
        low, high = sorted((float(levels[0]), float(levels[1])))
        if not np.isfinite(low) or not np.isfinite(high) or high <= low:
            return
        self._updating = True
        try:
            if update_colorbar:
                self.colorbar.setLevels((low, high))
            for image in self.images:
                image.setLevels((low, high))
        finally:
            self._updating = False

    def set_colormap(self, color_map):
        self.colorbar.setColorMap(color_map)
