"""Параметры фильтра, АЧХ и запуск фоновой фильтрации."""

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import QSignalBlocker

from Calculate.frequency_filter import calculate_frequency_response
from Worker.filter_worker import FilterWorker


class FilterControlsMixin:
        def configure_frequency_controls(self):
            # Граница должна быть строго меньше частоты Найквиста.
            """Ограничивает частоты значением Найквиста и синхронизирует ползунок с числовыми полями."""
            max_frequency = int(np.ceil(self.nyquist) - 1)
            if max_frequency < 2:
                raise ValueError("Частота Найквиста слишком мала для целочисленной настройки фильтра.")
            self.frequency_range_slider.setRange(1, max_frequency)
            for spin in (self.low_frequency_spin, self.high_frequency_spin):
                spin.setRange(1, max_frequency)
            low, high = self.frequency_range_slider.values()
            low = min(max(1, low), max_frequency - 1)
            high = min(max(low + 1, high), max_frequency)
            self.frequency_range_slider.setValues(low, high)
            self._sync_frequency_spinboxes(low, high)
            self.update_frequency_range(low, high)

        def _sync_frequency_spinboxes(self, low, high):
            """Устанавливает обе частоты в QSpinBox, временно блокируя сигналы для предотвращения циклических обновлений."""
            low_blocker = QSignalBlocker(self.low_frequency_spin)
            high_blocker = QSignalBlocker(self.high_frequency_spin)
            self.low_frequency_spin.setValue(int(low))
            self.high_frequency_spin.setValue(int(high))
            del low_blocker, high_blocker

        def _on_frequency_spin_changed(self, *_):
            """Переставляет соседнюю границу при необходимости и передаёт новые значения двухпозиционному ползунку."""
            low = self.low_frequency_spin.value()
            high = self.high_frequency_spin.value()
            sender = self.sender()
            if sender is self.low_frequency_spin and low >= high:
                high = min(self.high_frequency_spin.maximum(), low + 1)
                self.high_frequency_spin.setValue(high)
            elif sender is self.high_frequency_spin and high <= low:
                low = max(self.low_frequency_spin.minimum(), high - 1)
                self.low_frequency_spin.setValue(low)
            self.frequency_range_slider.setValues(low, high)

        def reset_filter_settings(self):
            """Возвращает частоты и порядок фильтра к значениям по умолчанию, не меняя графики и обработанные данные."""
            low = self._filter_defaults["low"]
            high = self._filter_defaults["high"]
            order = self._filter_defaults["order"]
            maximum = (
                int(np.ceil(self.nyquist) - 1)
                if self.nyquist is not None else 100
            )
            maximum = max(2, maximum)
            low = min(max(1, low), maximum - 1)
            high = min(max(low + 1, high), maximum)

            # Сохраняем режим фильтра: в однополосных режимах одна граница
            # остаётся на краю шкалы, как и при обычном управлении ползунком.
            mode = self.frequency_range_slider._mode
            if mode == "highpass":
                high = maximum
            elif mode == "lowpass":
                low = 1

            blockers = [
                QSignalBlocker(self.frequency_range_slider),
                QSignalBlocker(self.low_frequency_spin),
                QSignalBlocker(self.high_frequency_spin),
                QSignalBlocker(self.ui.sbFilterOrder),
            ]
            self.frequency_range_slider.setValues(low, high)
            self._sync_frequency_spinboxes(low, high)
            self.ui.sbFilterOrder.setValue(order)
            del blockers

        def get_filter_parameters(self):
            """Определяет тип фильтра по выбранному пункту и проверяет частоты и порядок перед обработкой."""
            text = self.ui.cmbFilterType.currentText().lower()
            if "high" in text or "высок" in text:
                kind = "highpass"
            elif "low" in text or "низк" in text:
                kind = "lowpass"
            elif "band" in text or "полос" in text:
                kind = "bandpass"
            else:
                raise ValueError("Выберите High-Pass, Low-Pass или Band-Pass.")
            if self.nyquist is None:
                raise ValueError("Сначала загрузите SEG-Y-файл.")

            low_value, high_value = self.frequency_range_slider.values()
            low = float(low_value)
            high = float(high_value)
            order = int(self.ui.sbFilterOrder.value())
            if kind == "highpass" and not 0 < low < self.nyquist:
                raise ValueError("Частота среза должна быть между 0 и частотой Найквиста.")
            if kind == "lowpass" and not 0 < high < self.nyquist:
                raise ValueError("Частота среза должна быть между 0 и частотой Найквиста.")
            if kind == "bandpass" and not 0 < low < high < self.nyquist:
                raise ValueError("Для Band-Pass: 0 < нижняя частота < верхняя частота < Найквист.")
            if not 1 <= order <= 10:
                raise ValueError("Порядок фильтра должен быть от 1 до 10.")
            return kind, low, high, order

        def update_filter_controls(self, *_):
            # Неиспользуемая граница автоматически уходит к соответствующему
            # краю шкалы и блокируется для перетаскивания.
            """Настраивает активные границы ползунка и пересчитывает АЧХ по текущим параметрам фильтра."""
            filter_text = self.ui.cmbFilterType.currentText().lower()
            if "high" in filter_text or "высок" in filter_text:
                self.frequency_range_slider.setMode("highpass")
            elif "low" in filter_text or "низк" in filter_text:
                self.frequency_range_slider.setMode("lowpass")
            else:
                self.frequency_range_slider.setMode("bandpass")

            low, high = self.frequency_range_slider.values()
            if hasattr(self, "low_frequency_spin"):
                self.low_frequency_spin.setEnabled(
                    self.frequency_range_slider._mode != "lowpass"
                )
                self.high_frequency_spin.setEnabled(
                    self.frequency_range_slider._mode != "highpass"
                )
            if hasattr(self, "low_frequency_spin"):
                self._sync_frequency_spinboxes(low, high)
            if self.nyquist is None:
                self.frequency_plot.clear()
                return
            try:
                kind, low, high, order = self.get_filter_parameters()
                frequencies, response = calculate_frequency_response(
                    kind, low, high, order, 1.0 / self.dt
                )
                self.frequency_plot.clear()
                self.frequency_plot.plot(frequencies, response, pen=pg.mkPen((35, 110, 190), width=2))
                self.frequency_plot.setXRange(0, self.nyquist, padding=0)
                self.frequency_plot.setYRange(0, 1.1, padding=0)
                self.statusBar().showMessage(
                    f"АЧХ: {kind}, порядок {order}; частота Найквиста {self.nyquist:.2f} Гц"
                )
            except ValueError as exc:
                self.frequency_plot.clear()
                self.statusBar().showMessage(str(exc))

        def apply_filter(self):
            """Проверяет параметры и запускает фильтрацию в отдельном QRunnable, не блокируя интерфейс."""
            if self.seismic_data is None or self.dt is None:
                QMessageBox.warning(self, "Нет данных", "Сначала загрузите SEG-Y-файл.")
                return
            try:
                kind, low, high, order = self.get_filter_parameters()
            except ValueError as exc:
                QMessageBox.warning(self, "Некорректные параметры фильтра", str(exc))
                return

            self.ui.btnApplyFilter.setEnabled(False)
            self.ui.btnLoadSegy.setEnabled(False)
            self.save_button.setEnabled(False)
            self.statusBar().showMessage("Выполняется частотная фильтрация…")
            worker = FilterWorker(
                self.seismic_data, kind, low, high, order, 1.0 / self.dt
            )
            self.filter_worker = worker  # удерживаем ссылку до завершения QRunnable
            generation = self._file_generation
            worker.signals.finished.connect(
                lambda result, token=generation: self.on_filter_finished(result, token)
            )
            worker.signals.error.connect(
                lambda message, token=generation: self.on_filter_error(message, token)
            )
            self.thread_pool.start(worker)

        def _unlock_controls(self):
            """Повторно включает элементы управления после завершения или ошибки фоновой фильтрации."""
            self.ui.btnApplyFilter.setEnabled(True)
            self.ui.btnLoadSegy.setEnabled(True)
            self.save_button.setEnabled(self.has_filtered_result)
            self.filter_worker = None

        def on_filter_finished(self, result, generation=None):
            """Проверяет актуальность и размер результата, сохраняет его и запускает обновление изображения."""
            if generation is not None and generation != self._file_generation:
                return
            try:
                filtered = np.asarray(result, dtype=np.float32)
                if filtered.shape != self.seismic_data.shape:
                    raise ValueError(
                        "Результат фильтрации имеет размер, отличный от исходных данных."
                    )
                self.filtered_data = filtered
                self.has_filtered_result = True
                self._schedule_image_render()
                self.wipe_line.setVisible(True)
                self.filtered_tag.setVisible(True)
                self.original_tag.setVisible(True)
                self.statusBar().showMessage(
                    "Фильтрация завершена. Перетаскивайте вертикальную шторку для сравнения."
                )
            except Exception as exc:
                QMessageBox.critical(self, "Ошибка обновления разреза", str(exc))
                self.statusBar().showMessage("Не удалось обновить результат фильтрации.")
            finally:
                # Интерфейс разблокируется даже при ошибке обновления графика.
                self._unlock_controls()

        def on_filter_error(self, message, generation=None):
            """Обрабатывает ошибку фильтрации, разблокирует элементы управления и выводит сообщение."""
            if generation is not None and generation != self._file_generation:
                return
            self._unlock_controls()
            QMessageBox.critical(self, "Ошибка фильтрации", message)
            self.statusBar().showMessage("Фильтрация не выполнена.")
