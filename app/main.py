import sys

import numpy as np
import segyio
import pyqtgraph as pg

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QFileDialog,
    QMessageBox,
)

from app.main_window import Ui_MainWindow


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        # Данные SEG-Y
        self.seismic_data = None
        self.dt = None
        self.file_path = None

        # График исходного сейсмического разреза
        self.original_plot = pg.PlotWidget()
        self.original_plot.setLabel("left", "Время", units="мс")
        self.original_plot.setLabel("bottom", "Номер трассы")
        self.original_plot.showGrid(x=True, y=True)

        self.ui.originalSeismicWidget.layout().addWidget(
            self.original_plot
        )

        # График отфильтрованного разреза
        self.filtered_plot = pg.PlotWidget()
        self.filtered_plot.setLabel("left", "Время", units="мс")
        self.filtered_plot.setLabel("bottom", "Номер трассы")
        self.filtered_plot.showGrid(x=True, y=True)

        self.ui.filteredSeismicWidget.layout().addWidget(
            self.filtered_plot
        )

        # График амплитудно-частотной характеристики
        self.frequency_plot = pg.PlotWidget()
        self.frequency_plot.setLabel("left", "Амплитуда")
        self.frequency_plot.setLabel("bottom", "Частота", units="Гц")
        self.frequency_plot.showGrid(x=True, y=True)
        self.frequency_plot.setYRange(0, 1.1)

        self.ui.frequencyResponseWidget.layout().addWidget(
            self.frequency_plot
        )
        # Подключаем кнопку открытия SEG-Y
        self.ui.btnLoadSegy.clicked.connect(self.load_segy_file)

        # Оставляем тестовые данные для проверки существующего интерфейса
        self.create_test_data()

    def load_segy_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите файл SEG-Y",
            "",
            "SEG-Y files (*.sgy *.segy);;All files (*)"
        )

        if not file_path:
            return

        try:
            with segyio.open(
                file_path,
                "r",
                ignore_geometry=True
            ) as segy_file:

                # Читаем все трассы.
                # На этом этапе форма массива:
                # (количество трасс, количество отсчётов).
                traces = np.stack(
                    list(segy_file.trace),
                    axis=0
                ).astype(np.float32)

                # Интервал дискретизации хранится в микросекундах.
                dt_us = segy_file.bin[segyio.BinField.Interval]

                if dt_us <= 0:
                    raise ValueError(
                        "В SEG-Y не указан корректный интервал дискретизации."
                    )

                self.dt = dt_us / 1_000_000

            # Переставляем оси:
            # строки — временные отсчёты,
            # столбцы — трассы.
            self.seismic_data = traces.T.copy()
            self.file_path = file_path

            samples, trace_count = self.seismic_data.shape
            sampling_ms = self.dt * 1000
            nyquist = 1.0 / (2.0 * self.dt)

            print(f"Файл: {self.file_path}")
            print(f"Размер массива: {self.seismic_data.shape}")
            print(f"Количество трасс: {trace_count}")
            print(f"Количество отсчётов: {samples}")
            print(f"Интервал дискретизации: {sampling_ms:.3f} мс")
            print(f"Частота Найквиста: {nyquist:.2f} Гц")
            print("Минимальная амплитуда:", float(np.min(self.seismic_data)))
            print("Максимальная амплитуда:", float(np.max(self.seismic_data)))

            self.ui.lblFileName.setText(self.file_path.split("/")[-1])
            self.statusBar().showMessage(f"Файл прочитан: {self.file_path.split('/')[-1]}")

        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка чтения SEG-Y",
                str(error)
            )
        self.original_image.setImage(self.seismic_data)
        self.filtered_image.setImage(self.seismic_data.copy())

        amplitude = np.max(np.abs(self.seismic_data))

        self.original_image.setLevels([-amplitude, amplitude])
        self.filtered_image.setLevels([-amplitude, amplitude])

        self.original_plot.autoRange()
        self.filtered_plot.autoRange()

    def create_test_data(self):
        # Параметры тестового разреза
        traces = 100
        samples = 500
        dt = 0.002  # 2 мс

        # Ось времени
        time = np.arange(samples) * dt

        # Создаём пустой массив сейсмических данных
        seismic_data = np.zeros((samples, traces))

        # Генерируем сигнал для каждой трассы
        for i in range(traces):
            frequency = 20 + i * 0.5

            signal = np.sin(2 * np.pi * frequency * time)
            signal += 0.5 * np.sin(2 * np.pi * 45 * time)

            noise = np.random.normal(0, 0.15, samples)
            seismic_data[:, i] = signal + noise

        self.test_data = seismic_data

        self.original_image = pg.ImageItem(axisOrder="row-major")
        self.filtered_image = pg.ImageItem(axisOrder="row-major")

        self.original_image.setImage(seismic_data)
        self.filtered_image.setImage(seismic_data.copy())

        self.seismic_colormap = self.create_seismic_colormap()
        lut = self.seismic_colormap.getLookupTable(0.0, 1.0, 256)

        self.original_image.setLookupTable(lut)
        self.filtered_image.setLookupTable(lut)

        self.ui.cmbColorMap.currentTextChanged.connect(
            self.update_colormap
        )

        amplitude = np.max(np.abs(seismic_data))
        self.original_image.setLevels([-amplitude, amplitude])
        self.filtered_image.setLevels([-amplitude, amplitude])

        self.original_plot.clear()
        self.filtered_plot.clear()

        self.original_plot.addItem(self.original_image)
        self.filtered_plot.addItem(self.filtered_image)

        self.original_plot.getViewBox().invertY(True)
        self.filtered_plot.getViewBox().invertY(True)

        self.original_plot.autoRange()
        self.filtered_plot.autoRange()

    def create_seismic_colormap(self):
        positions = np.array([0.0, 0.5, 1.0])

        colors = np.array([
            [0, 0, 180, 255],
            [255, 255, 255, 255],
            [180, 0, 0, 255]
        ])

        return pg.ColorMap(positions, colors)

    def update_colormap(self, name):
        if name == "Seismic":
            colormap = self.create_seismic_colormap()

        elif name == "Gray":
            colormap = pg.ColorMap(
                [0.0, 1.0],
                [
                    [0, 0, 0, 255],
                    [255, 255, 255, 255]
                ]
            )
        else:
            return

        lut = colormap.getLookupTable(0.0, 1.0, 256)
        self.original_image.setLookupTable(lut)
        self.filtered_image.setLookupTable(lut)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())
