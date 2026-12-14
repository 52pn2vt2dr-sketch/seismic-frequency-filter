"""Точка входа и связывание GUI с вычислительными модулями."""

import sys
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF, Qt, QThreadPool
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QGroupBox, QLabel, QMainWindow,
    QMessageBox, QVBoxLayout, QSizePolicy, QWidget,
)

from app.main_window import Ui_MainWindow
from Calculate.frequency_filter import calculate_frequency_response
from Worker.filter_worker import FilterWorker
from src.segy_io import read_segy
from UI.frequency_range_slider import FrequencyRangeSlider
from UI.amplitude_colorbar import AmplitudeColorbarController


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.seismic_data = None
        self.filtered_data = None
        self.dt = None
        self.nyquist = None
        self.file_path = None
        self.image_rect = None
        self.current_levels = (-1.0, 1.0)
        self.contrast_percentile = 99.0
        self.filter_worker = None
        self.thread_pool = QThreadPool.globalInstance()

        self.seismic_colormaps = {
            "Seismic": pg.ColorMap(
                pos=np.array([0.0, 0.5, 1.0]),
                color=np.array([[0, 0, 180, 255], [255, 255, 255, 255], [180, 0, 0, 255]]),
            ),
            "Gray": pg.ColorMap(
                pos=np.array([0.0, 1.0]),
                color=np.array([[0, 0, 0, 255], [255, 255, 255, 255]]),
            ),
        }

        self._create_plots()
        self._create_frequency_range_slider()
        self._connect_controls()

    def _create_plots(self):
        self.original_plot = pg.PlotWidget(background=None)
        self._configure_seismic_plot(self.original_plot)
        self.original_image = pg.ImageItem(axisOrder="row-major")
        self.original_plot.addItem(self.original_image)
        self.original_plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.ui.originalSeismicWidget.layout().addWidget(self.original_plot)

        self.filtered_plot = pg.PlotWidget(background=None)
        self._configure_seismic_plot(self.filtered_plot)
        self.filtered_image = pg.ImageItem(axisOrder="row-major")
        self.filtered_plot.addItem(self.filtered_image)
        self.filtered_plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.ui.filteredSeismicWidget.layout().addWidget(self.filtered_plot)
        self.original_plot.setMinimumSize(0, 260)
        self.filtered_plot.setMinimumSize(0, 260)
        self.ui.horizontalLayout.setStretch(0, 1)
        self.ui.horizontalLayout.setStretch(1, 1)

        self.frequency_plot = pg.PlotWidget(background=None)
        self.frequency_plot.setLabel("left", "Амплитуда")
        self.frequency_plot.setLabel("bottom", "Частота", units="Гц")
        self.frequency_plot.showGrid(x=True, y=True, alpha=0.2)
        self.frequency_plot.setYRange(0, 1.1)
        self.ui.frequencyResponseWidget.layout().addWidget(self.frequency_plot)

        # Общая цветовая шкала вынесена за пределы обоих графиков.
        # Поэтому область построения исходной и обработанной сейсмограмм
        # имеет одинаковую ширину.
        # Цветовая шкала размещается в отдельном контейнере из main_window.ui.
        # Логика интерактивности и точности вынесена в UI/amplitude_colorbar.py.
        self.amplitude_colorbar = AmplitudeColorbarController(
            host=self.ui.amplitudeColorbarHost,
            images=(self.original_image, self.filtered_image),
            color_map=self.seismic_colormaps["Seismic"],
            initial_levels=self.current_levels,
        )
        self.original_colorbar = self.amplitude_colorbar.colorbar

    @staticmethod
    def _configure_seismic_plot(plot):
        plot.setLabel("bottom", "Номер трассы")
        plot.setLabel("left", "Время", units="мс")
        plot.showGrid(x=True, y=True, alpha=0.2)
        plot.getViewBox().invertY(True)

    def _create_frequency_range_slider(self):
        """Заменяет два отдельных частотных ползунка одним двухпозиционным."""
        # Виджет создаётся программно в папке UI и вставляется в существующий
        # layout Qt Designer. Никакого frequencyRangeContainer в .ui не требуется.
        self.frequency_range_host = QWidget(self.ui.groupAdjust)
        self.frequency_range_host.setObjectName("frequencyRangeHost")
        host_layout = QVBoxLayout(self.frequency_range_host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        self.frequency_range_slider = FrequencyRangeSlider(self.frequency_range_host)
        host_layout.addWidget(self.frequency_range_slider)

        # Вставляем ползунок перед подписью порядка фильтра, сохраняя
        # остальные элементы исходной формы без изменений.
        order_index = self.ui.verticalLayout_4.indexOf(self.ui.lblOrder)
        if order_index < 0:
            self.ui.verticalLayout_4.addWidget(self.frequency_range_host)
        else:
            self.ui.verticalLayout_4.insertWidget(order_index, self.frequency_range_host)

        self.frequency_range_slider.setRange(1, 100)
        self.frequency_range_slider.setValues(10, 40)
        self.frequency_range_slider.valuesChanged.connect(self.update_frequency_range)

    def update_frequency_range(self, low, high):
        self.ui.lblLowFreqValue.setText(f"{low} Гц")
        self.ui.lblHighFreqValue.setText(f"{high} Гц")
        self.update_filter_controls()

    def _connect_controls(self):
        self.ui.btnLoadSegy.clicked.connect(self.load_segy_file)
        self.ui.sliderContrast.setRange(900, 999)
        self.ui.sliderContrast.setValue(990)
        self.ui.lblContrastValue.setText("99.0 %")
        self.ui.sliderContrast.valueChanged.connect(self.update_contrast)
        self.ui.cmbColorMap.currentTextChanged.connect(self.update_colormap)
        self.ui.cmbColorMap.setCurrentText("Seismic")

        self.ui.sbFilterOrder.setRange(1, 10)
        self.ui.sbFilterOrder.setValue(4)
        self.ui.sbFilterOrder.valueChanged.connect(self.update_filter_controls)
        self.ui.cmbFilterType.currentTextChanged.connect(self.update_filter_controls)
        self.ui.btnApplyFilter.clicked.connect(self.apply_filter)

    @staticmethod
    def calculate_display_levels(data, percentile=99.0):
        finite_abs = np.abs(np.asarray(data)[np.isfinite(data)])
        if finite_abs.size == 0:
            raise ValueError("В SEG-Y нет конечных значений амплитуды.")
        limit = float(np.percentile(finite_abs, percentile))
        if not np.isfinite(limit) or limit <= 0:
            limit = float(np.max(finite_abs))
        if limit <= 0:
            limit = 1.0
        return -limit, limit

    def display_seismic_data(self, data, dt_seconds):
        data = np.asarray(data, dtype=np.float32)
        if data.ndim != 2 or data.size == 0:
            raise ValueError("Ожидается непустой двумерный массив: отсчёты × трассы.")
        if not np.isfinite(data).all():
            raise ValueError("В данных присутствуют NaN или бесконечные значения.")
        if dt_seconds <= 0:
            raise ValueError("Интервал дискретизации должен быть положительным.")

        samples, traces = data.shape
        time_end_ms = samples * dt_seconds * 1000.0
        self.image_rect = QRectF(-0.5, 0.0, float(traces), float(time_end_ms))
        self.seismic_data = data.copy()
        self.filtered_data = data.copy()
        # Фиксируем опорную амплитуду один раз по исходному набору данных.
        # Она не зависит от процентиля контрастности и не пересчитывается
        # после фильтрации, поэтому шаг цветовой шкалы остаётся постоянным.
        self.amplitude_colorbar.set_step_reference(self.seismic_data)
        self.dt = float(dt_seconds)
        self.nyquist = 1.0 / (2.0 * self.dt)

        # Одинаковый процентиль по объединённым данным для обеих сейсмограмм.
        display_values = np.concatenate((self.seismic_data.ravel(), self.filtered_data.ravel()))
        levels = self.calculate_display_levels(display_values, self.contrast_percentile)
        self.current_levels = levels
        self._set_image(self.original_image, self.seismic_data, levels)
        self._set_image(self.filtered_image, self.filtered_data, levels)
        self.original_colorbar.setLevels(levels)
        for plot in (self.original_plot, self.filtered_plot):
            plot.setXRange(-0.5, traces - 0.5, padding=0)
            plot.setYRange(0.0, time_end_ms, padding=0)
        self.configure_frequency_controls()
        self.update_filter_controls()

    def _set_image(self, image_item, data, levels=None):
        if levels is None:
            levels = self.current_levels
        image_item.setImage(data, autoLevels=False, levels=levels, autoDownsample=True)
        if self.image_rect is not None:
            image_item.setRect(self.image_rect)

    def _update_colorbar_ticks(self, levels):
        self.amplitude_colorbar.set_levels(levels)

    def _apply_shared_levels(self, levels, update_colorbar=False):
        """Применяет одинаковые числовые уровни к двум сейсмическим изображениям."""
        low, high = sorted((float(levels[0]), float(levels[1])))
        if not np.isfinite(low) or not np.isfinite(high) or high <= low:
            return
        self.current_levels = (low, high)
        # ColorBarItem уже связан с обоими ImageItem через setImageItem().
        # setLevels() обновляет шкалу и оба разреза одним действием.
        self.amplitude_colorbar.set_levels(self.current_levels, update_colorbar=update_colorbar)

    def update_contrast(self, slider_value):
        self.contrast_percentile = slider_value / 10.0
        self.ui.lblContrastValue.setText(f"{self.contrast_percentile:.1f} %")
        if self.seismic_data is None:
            return
        # Процентиль задаёт исходный симметричный диапазон шкалы.
        display_values = np.concatenate((self.seismic_data.ravel(), self.filtered_data.ravel()))
        levels = self.calculate_display_levels(display_values, self.contrast_percentile)
        self._apply_shared_levels(levels, update_colorbar=True)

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
        self.filter_worker = None

    def on_filter_finished(self, result):
        self.filtered_data = np.asarray(result, dtype=np.float32)
        combined = np.concatenate((self.seismic_data.ravel(), self.filtered_data.ravel()))
        levels = self.calculate_display_levels(combined, self.contrast_percentile)
        self.current_levels = levels
        self._set_image(self.original_image, self.seismic_data, levels)
        self._set_image(self.filtered_image, self.filtered_data, levels)
        self.amplitude_colorbar.set_levels(levels, update_colorbar=True)
        self._unlock_controls()
        self.statusBar().showMessage("Фильтрация завершена.")

    def on_filter_error(self, message):
        self._unlock_controls()
        QMessageBox.critical(self, "Ошибка фильтрации", message)
        self.statusBar().showMessage("Фильтрация не выполнена.")

    def load_segy_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл SEG-Y", "", "SEG-Y files (*.sgy *.segy);;All files (*)"
        )
        if not file_path:
            return
        try:
            data, dt_seconds, metadata = read_segy(file_path)
            self.display_seismic_data(data, dt_seconds)
            self.file_path = file_path
            self.ui.lblFileName.setText(Path(file_path).name)
            duration = metadata["sample_count"] * dt_seconds
            self.statusBar().showMessage(
                f"Загружен {metadata['file_name']}: {metadata['trace_count']} трасс, "
                f"{metadata['sample_count']} отсчётов, {duration:.3f} с; "
                f"Найквист {self.nyquist:.2f} Гц"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка чтения SEG-Y", str(exc))

    def update_colormap(self, name):
        colormap = self.seismic_colormaps.get(name)
        if colormap is None:
            return
        lut = colormap.getLookupTable(0.0, 1.0, 256, alpha=True)
        self.original_image.setLookupTable(lut)
        self.filtered_image.setLookupTable(lut)
        self.amplitude_colorbar.set_colormap(colormap)
        self.amplitude_colorbar.set_levels(self.current_levels, update_colorbar=True)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
