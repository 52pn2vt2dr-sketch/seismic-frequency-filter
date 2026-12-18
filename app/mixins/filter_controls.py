"""Параметры фильтра, АЧХ и запуск фоновой фильтрации."""

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import QMessageBox

from Calculate.frequency_filter import calculate_frequency_response
from Worker.filter_worker import FilterWorker


class FilterControlsMixin:
        def configure_frequency_controls(self):
            # Граница должна быть строго меньше частоты Найквиста.
            max_frequency = int(np.ceil(self.nyquist) - 1)
            if max_frequency < 2:
                raise ValueError("Частота Найквиста слишком мала для целочисленной настройки фильтра.")
            self.frequency_range_slider.setRange(1, max_frequency)
            low, high = self.frequency_range_slider.values()
            low = min(max(1, low), max_frequency - 1)
            high = min(max(low + 1, high), max_frequency)
            self.frequency_range_slider.setValues(low, high)
            self.update_frequency_range(low, high)

        def get_filter_parameters(self):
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
            filter_text = self.ui.cmbFilterType.currentText().lower()
            if "high" in filter_text or "высок" in filter_text:
                self.frequency_range_slider.setMode("highpass")
            elif "low" in filter_text or "низк" in filter_text:
                self.frequency_range_slider.setMode("lowpass")
            else:
                self.frequency_range_slider.setMode("bandpass")

            low, high = self.frequency_range_slider.values()
            self.ui.lblLowFreqValue.setText(f"{low} Гц")
            self.ui.lblHighFreqValue.setText(f"{high} Гц")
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
            worker.signals.finished.connect(self.on_filter_finished)
            worker.signals.error.connect(self.on_filter_error)
            self.thread_pool.start(worker)

        def _unlock_controls(self):
            self.ui.btnApplyFilter.setEnabled(True)
            self.ui.btnLoadSegy.setEnabled(True)
            self.save_button.setEnabled(self.has_filtered_result)
            self.filter_worker = None

        def on_filter_finished(self, result):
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

        def on_filter_error(self, message):
            self._unlock_controls()
            QMessageBox.critical(self, "Ошибка фильтрации", message)
            self.statusBar().showMessage("Фильтрация не выполнена.")
