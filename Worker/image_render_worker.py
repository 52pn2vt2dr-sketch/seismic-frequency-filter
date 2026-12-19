"""Фоновое преобразование амплитудных матриц в RGBA."""

import numpy as np
from PySide6.QtCore import QObject, QRunnable, Signal


class RenderSignals(QObject):
    finished = Signal(int, object, object)
    error = Signal(int, str)


class ImageRenderWorker(QRunnable):
    """Преобразует две матрицы в RGBA вне GUI-потока."""

    def __init__(self, generation, original, filtered, levels, lut):
        """Инициализирует объект и его состояние, затем настраивает базовый класс или рабочие параметры."""
        super().__init__()
        self.generation = int(generation)
        self.original = original
        self.filtered = filtered
        self.low, self.high = map(float, levels)
        self.lut = np.asarray(lut, dtype=np.uint8)
        self.signals = RenderSignals()

    @staticmethod
    def _map_to_rgba(data, low, high, lut):
        """Нормализует амплитуды в диапазон индексов палитры и формирует непрерывный RGBA-массив."""
        if not np.isfinite(low) or not np.isfinite(high) or high <= low:
            raise ValueError("Некорректный диапазон амплитуд для отображения.")
        values = np.asarray(data, dtype=np.float32)
        scale = 255.0 / (high - low)
        indices = np.clip((values - low) * scale, 0.0, 255.0).astype(np.uint8)
        rgba = lut[indices]
        if rgba.ndim != 3 or rgba.shape[2] != 4:
            raise ValueError("Цветовая таблица должна содержать четыре канала RGBA.")
        return np.ascontiguousarray(rgba, dtype=np.uint8)

    def run(self):
        """Выполняет назначенную операцию в рабочем потоке и отправляет сигнал с результатом либо ошибкой."""
        try:
            original_rgba = self._map_to_rgba(self.original, self.low, self.high, self.lut)
            filtered_rgba = self._map_to_rgba(self.filtered, self.low, self.high, self.lut)
            self.signals.finished.emit(self.generation, original_rgba, filtered_rgba)
        except Exception as exc:
            self.signals.error.emit(self.generation, str(exc))
