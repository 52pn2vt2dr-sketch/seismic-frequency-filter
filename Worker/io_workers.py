"""Фоновые задачи ввода-вывода и подготовки статистики SEG-Y."""
from PySide6.QtCore import QObject, QRunnable, Signal
import numpy as np
from threading import Event

from src.segy_io import read_segy, write_segy


class TaskSignals(QObject):
    finished = Signal(object)
    error = Signal(str)


class SegyLoadWorker(QRunnable):
    """Читает SEG-Y и считает статистики/гистограмму вне GUI-потока."""
    def __init__(self, file_path, bins=120):
        """Инициализирует объект и его состояние, затем настраивает базовый класс или рабочие параметры."""
        super().__init__()
        self.file_path = str(file_path)
        self.bins = int(bins)
        self.signals = TaskSignals()
        self._cancel_event = Event()

    def cancel(self):
        """Устанавливает флаг отмены, чтобы фоновая задача не публиковала устаревший результат."""
        self._cancel_event.set()

    def run(self):
        """Выполняет назначенную операцию в рабочем потоке и отправляет сигнал с результатом либо ошибкой."""
        try:
            if self._cancel_event.is_set():
                return
            data, dt_seconds, metadata = read_segy(self.file_path)
            if self._cancel_event.is_set():
                return
            if not np.isfinite(data).all():
                raise ValueError("В SEG-Y присутствуют NaN или бесконечные значения.")
            finite = data.ravel()
            if finite.size == 0:
                raise ValueError("В SEG-Y нет конечных значений амплитуды.")
            abs_values = np.abs(finite)
            display_limit = float(np.percentile(abs_values, 99.0))
            if not np.isfinite(display_limit) or display_limit <= 0:
                display_limit = float(abs_values.max())
            if display_limit <= 0:
                display_limit = 1.0
            hist_limit = float(np.percentile(abs_values, 99.8))
            if not np.isfinite(hist_limit) or hist_limit <= 0:
                hist_limit = float(abs_values.max())
            if hist_limit <= 0:
                hist_limit = 1.0
            counts, edges = np.histogram(finite, bins=self.bins,
                                         range=(-hist_limit, hist_limit))
            result = {
                "data": data,
                "dt_seconds": dt_seconds,
                "metadata": metadata,
                "levels": (-display_limit, display_limit),
                "histogram_counts": counts,
                "histogram_edges": edges,
                "histogram_min_gap": max(hist_limit * 1e-6, np.finfo(float).eps),
            }
            if not self._cancel_event.is_set():
                self.signals.finished.emit(result)
        except Exception as exc:
            if not self._cancel_event.is_set():
                self.signals.error.emit(str(exc))


class SegySaveWorker(QRunnable):
    """Сохраняет SEG-Y вне GUI-потока."""
    def __init__(self, source_path, output_path, data):
        """Инициализирует объект и его состояние, затем настраивает базовый класс или рабочие параметры."""
        super().__init__()
        self.source_path = str(source_path)
        self.output_path = str(output_path)
        # Во время сохранения кнопки загрузки/фильтрации заблокированы,
        # поэтому массив остаётся неизменным; копировать его в GUI не нужно.
        self.data = np.asarray(data, dtype=np.float32)
        self.signals = TaskSignals()

    def run(self):
        """Выполняет назначенную операцию в рабочем потоке и отправляет сигнал с результатом либо ошибкой."""
        try:
            write_segy(self.source_path, self.output_path, self.data)
            self.signals.finished.emit(self.output_path)
        except Exception as exc:
            self.signals.error.emit(str(exc))
