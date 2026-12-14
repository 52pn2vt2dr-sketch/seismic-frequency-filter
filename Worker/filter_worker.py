"""Qt worker для запуска фильтрации вне главного GUI-потока."""

from PySide6.QtCore import QObject, QRunnable, Signal

from Calculate.frequency_filter import apply_frequency_filter


class FilterWorkerSignals(QObject):
    finished = Signal(object)
    error = Signal(str)


class FilterWorker(QRunnable):
    def __init__(self, data, filter_type, low_cutoff, high_cutoff, order, sampling_rate):
        super().__init__()
        self.data = data.copy()
        self.filter_type = filter_type
        self.low_cutoff = low_cutoff
        self.high_cutoff = high_cutoff
        self.order = order
        self.sampling_rate = sampling_rate
        self.signals = FilterWorkerSignals()

    def run(self):
        try:
            result = apply_frequency_filter(
                self.data, self.filter_type, self.low_cutoff,
                self.high_cutoff, self.order, self.sampling_rate
            )
            self.signals.finished.emit(result)
        except Exception as exc:
            self.signals.error.emit(str(exc))
