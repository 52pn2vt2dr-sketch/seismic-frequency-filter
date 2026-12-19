"""Создание графиков и связывание элементов формы."""

import pyqtgraph as pg
from PySide6.QtWidgets import QSizePolicy

from UI.wipe_image_item import WipeImageItem


class PlotSetupMixin:
        def _create_plots(self):
            # Слева: исходный разрез со шторкой (отфильтрованная часть поверх исходника).
            # Справа: полный обработанный разрез без наложения.
            """Создаёт графики разрезов, АЧХ и гистограммы, настраивая их оси и вспомогательные элементы."""
            self.original_plot = pg.PlotWidget(background=None)
            self._configure_seismic_plot(self.original_plot)
            self.original_image = pg.ImageItem(axisOrder="row-major")
            self.filtered_image = WipeImageItem(axisOrder="row-major")
            self.original_plot.addItem(self.original_image)
            self.filtered_image.setZValue(10)
            self.original_plot.addItem(self.filtered_image)
            self.original_plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.original_plot.setMinimumSize(0, 300)
            self.ui.originalSeismicWidget.layout().addWidget(self.original_plot)

            self.filtered_plot = pg.PlotWidget(background=None)
            self._configure_seismic_plot(self.filtered_plot)
            self.filtered_full_image = pg.ImageItem(axisOrder="row-major")
            self.filtered_plot.addItem(self.filtered_full_image)
            self.filtered_plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.filtered_plot.setMinimumSize(0, 300)
            self.ui.filteredSeismicWidget.layout().addWidget(self.filtered_plot)
            # Масштаб и перемещение у разрезов независимые: пользователь управляет
            # только тем графиком, над которым находится курсор.

            self.wipe_line = pg.InfiniteLine(
                pos=0, angle=90, movable=True,
                pen=pg.mkPen((25, 145, 190), width=3),
                hoverPen=pg.mkPen((0, 190, 220), width=4),
            )
            self.wipe_line.setZValue(30)
            self.wipe_line.sigPositionChanged.connect(self._on_wipe_moved)
            self.original_plot.addItem(self.wipe_line)
            self.wipe_line.setVisible(False)

            self.filtered_tag = pg.TextItem("ОБРАБОТАНО", color=(255, 255, 255),
                                            fill=pg.mkBrush(20, 110, 145, 190), anchor=(0, 0))
            self.original_tag = pg.TextItem("ИСХОДНИК", color=(255, 255, 255),
                                            fill=pg.mkBrush(45, 50, 60, 175), anchor=(1, 0))
            self.filtered_tag.setZValue(20)
            self.original_tag.setZValue(20)
            self.original_plot.addItem(self.filtered_tag)
            self.original_plot.addItem(self.original_tag)
            self.filtered_tag.setVisible(False)
            self.original_tag.setVisible(False)

            # АЧХ и гистограмма находятся в одном блоке; гистограмма управляет
            # нижней и верхней границами отображаемой амплитуды непосредственно.
            self.frequency_plot = pg.PlotWidget(background=None)
            self.frequency_plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.frequency_plot.setMinimumSize(0, 0)
            self.frequency_plot.setLabel("left", "Коэффициент передачи |H(f)|")
            self.frequency_plot.setLabel("bottom", "Частота", units="Гц")
            self.frequency_plot.showGrid(x=True, y=True, alpha=0.2)
            self.frequency_plot.setYRange(0, 1.1)
            self.ui.frequencyResponseWidget.layout().addWidget(self.frequency_plot, 1)

            self.histogram_plot = pg.PlotWidget(background=None)
            self.histogram_plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.histogram_plot.setMinimumSize(0, 0)
            self.histogram_plot.setLabel("bottom", "Амплитуда отсчётов", units="a.u.")
            self.histogram_plot.setLabel("left", "Количество отсчётов", units="шт.")
            self.histogram_plot.showGrid(x=True, y=True, alpha=0.18)
            self.histogram_plot.getViewBox().setMouseEnabled(x=False, y=False)
            self.histogram_plot.getViewBox().setMenuEnabled(False)
            self.histogram_bars = None
            self.histogram_region = pg.LinearRegionItem(
                values=(-1.0, 1.0),
                orientation="vertical",
                brush=pg.mkBrush(35, 110, 190, 35),
                pen=pg.mkPen((35, 110, 190), width=2),
                movable=True,
                bounds=(-1.0, 1.0),
                swapMode="block",
            )
            self.histogram_region.setZValue(20)
            self.histogram_region.sigRegionChanged.connect(self._on_histogram_region_changed)
            self.histogram_region.sigRegionChangeFinished.connect(self._flush_pending_levels)
            self.histogram_plot.addItem(self.histogram_region)

            self.histogram_reset_button = self.ui.btnResetAmplitudeRange
            self.histogram_reset_button.clicked.connect(self.reset_histogram_range)

            # Высота заголовка АЧХ совпадает с фактической высотой кнопки в строке гистограммы,
            # поэтому оба PlotWidget начинаются на одном горизонтальном уровне.
            self.ui.lblFrequencyTitle.setFixedHeight(self.histogram_reset_button.sizeHint().height())

            # Заголовок и кнопка сброса уже размещены в верхней строке из Qt Designer;
            # программно добавляем только сам график под этой строкой.
            self.ui.histogramHostLayout.addWidget(self.histogram_plot, 1)

        def _configure_seismic_plot(self, plot):
            """Настраивает подписи, сетку и направление временной оси сейсмического разреза."""
            plot.setLabel("bottom", "Номер трассы")
            # Координаты по вертикали хранятся в секундах. PyQtGraph сам
            # подбирает корректный SI-префикс (с, мс, мкс) для подписей оси.
            plot.setLabel("left", "Время", units="s")
            plot.showGrid(x=True, y=True, alpha=0.2)
            plot.getViewBox().invertY(True)

        def _connect_controls(self):
            """Связывает виджеты из main_window.ui с обработчиками загрузки, фильтрации, сохранения и отображения."""
            self.save_button = self.ui.btnSaveSegy
            self.close_file_button = self.ui.btnCloseSegy
            self.reset_filter_button = self.ui.btnResetFilterSettings
            self.frequency_range_slider = self.ui.frequencyRangeSlider
            self.low_frequency_spin = self.ui.sbLowFrequency
            self.high_frequency_spin = self.ui.sbHighFrequency

            self.save_button.setEnabled(False)
            self.close_file_button.setEnabled(False)
            self.frequency_range_slider.setRange(1, 100)
            self.frequency_range_slider.setValues(10, 40)
            self.low_frequency_spin.setValue(10)
            self.high_frequency_spin.setValue(40)
            self.ui.sbFilterOrder.setRange(1, 10)
            self.ui.sbFilterOrder.setValue(4)

            self.ui.btnLoadSegy.clicked.connect(self.load_segy_file)
            self.save_button.clicked.connect(self.save_filtered_segy)
            self.close_file_button.clicked.connect(self.close_segy_file)
            self.reset_filter_button.clicked.connect(self.reset_filter_settings)
            self.frequency_range_slider.valuesChanged.connect(self.update_frequency_range)
            self.low_frequency_spin.valueChanged.connect(self._on_frequency_spin_changed)
            self.high_frequency_spin.valueChanged.connect(self._on_frequency_spin_changed)
            self.ui.cmbColorMap.currentTextChanged.connect(self.update_colormap)
            self.ui.cmbColorMap.setCurrentText("Seismic")
            self.ui.cmbFilterType.setEditable(False)
            self.ui.sbFilterOrder.valueChanged.connect(self.update_filter_controls)
            self.ui.cmbFilterType.currentTextChanged.connect(self.update_filter_controls)
            self.ui.btnApplyFilter.clicked.connect(self.apply_filter)
