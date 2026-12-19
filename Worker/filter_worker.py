"""Qt worker для запуска фильтрации вне главного GUI-потока."""

import numpy as np
from threading import Event
from PySide6.QtCore import QObject, QRunnable, Signal

from Calculate.frequency_filter import apply_frequency_filter


class FilterWorkerSignals(QObject):
    finished = Signal(object)
    error = Signal(str)


class FilterWorker(QRunnable):
    def __init__(self, data, filter_type, low_cutoff, high_cutoff, order, sampling_rate):
        """Инициализирует объект и его состояние, затем настраивает базовый класс или рабочие параметры."""
        super().__init__()
        # Исходный массив после загрузки не изменяется. Не копируем его
        # синхронно в обработчике GUI-события — рабочую копию создаёт ядро.
        self.data = data
        self.filter_type = filter_type
        self.low_cutoff = low_cutoff
        self.high_cutoff = high_cutoff
        self.order = order
        self.sampling_rate = sampling_rate
        self.signals = FilterWorkerSignals()
        self._cancel_event = Event()

    def cancel(self):
        """Устанавливает флаг отмены, чтобы фоновая задача не публиковала устаревший результат."""
        self._cancel_event.set()

    def run(self):
        """Выполняет назначенную операцию в рабочем потоке и отправляет сигнал с результатом либо ошибкой."""
        try:
            if self._cancel_event.is_set():
                return
            result = apply_frequency_filter(
                self.data, self.filter_type, self.low_cutoff,
                self.high_cutoff, self.order, self.sampling_rate
            )
            if self._cancel_event.is_set():
                return
            if not np.isfinite(result).all():
                raise ValueError("Результат фильтрации содержит NaN или бесконечные значения.")
            self.signals.finished.emit(result)
        except Exception as exc:
            if not self._cancel_event.is_set():
                self.signals.error.emit(str(exc))
