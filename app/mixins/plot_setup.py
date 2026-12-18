"""Создание графиков и связывание элементов формы."""

import pyqtgraph as pg
from PySide6.QtWidgets import QPushButton, QSizePolicy, QWidget, QVBoxLayout

from UI.frequency_range_slider import FrequencyRangeSlider
from UI.wipe_image_item import WipeImageItem


class PlotSetupMixin:
        def _create_save_button(self):
            """Добавляет отдельную кнопку сохранения под именем исходного файла."""
            self.save_button = QPushButton("Сохранить обработанный SEG-Y", self.ui.groupInput)
            self.save_button.setObjectName("btnSaveSegy")
            self.save_button.setEnabled(False)
            label_index = self.ui.verticalLayout_3.indexOf(self.ui.lblFileName)
            self.ui.verticalLayout_3.insertWidget(label_index + 1, self.save_button)
            self.save_button.clicked.connect(self.save_filtered_segy)

        def _create_plots(self):
            # Слева: исходный разрез со шторкой (отфильтрованная часть поверх исходника).
            # Справа: полный обработанный разрез без наложения.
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
            self.frequency_plot.setLabel("left", "Амплитуда")
            self.frequency_plot.setLabel("bottom", "Частота", units="Гц")
            self.frequency_plot.showGrid(x=True, y=True, alpha=0.2)
            self.frequency_plot.setYRange(0, 1.1)
            self.ui.frequencyResponseWidget.layout().addWidget(self.frequency_plot)

            self.histogram_plot = pg.PlotWidget(background=None)
            self.histogram_plot.setMinimumWidth(260)
            self.histogram_plot.setMinimumHeight(145)
            self.histogram_plot.setLabel("bottom", "Амплитуда")
            self.histogram_plot.setLabel("left", "Количество")
            self.histogram_plot.showGrid(x=True, y=True, alpha=0.18)
            self.histogram_plot.getViewBox().setMouseEnabled(x=False, y=False)
            self.histogram_plot.getViewBox().setMenuEnabled(False)
            self.histogram_bars = None
            line_pen = pg.mkPen((35, 110, 190), width=2)
            hover_pen = pg.mkPen((0, 170, 210), width=3)
            self.histogram_low_line = pg.InfiniteLine(
                angle=90, movable=True, pen=line_pen, hoverPen=hover_pen,
                label="Нижняя: {value:.4g}", labelOpts={"position": 0.92, "color": (35, 110, 190)}
            )
            self.histogram_high_line = pg.InfiniteLine(
                angle=90, movable=True, pen=line_pen, hoverPen=hover_pen,
                label="Верхняя: {value:.4g}", labelOpts={"position": 0.82, "color": (35, 110, 190)}
            )
            self.histogram_low_line.sigPositionChanged.connect(self._on_histogram_boundary_moved)
            self.histogram_high_line.sigPositionChanged.connect(self._on_histogram_boundary_moved)
            self.histogram_low_line.sigPositionChangeFinished.connect(self._flush_pending_levels)
            self.histogram_high_line.sigPositionChangeFinished.connect(self._flush_pending_levels)
            self.histogram_plot.addItem(self.histogram_low_line)
            self.histogram_plot.addItem(self.histogram_high_line)
            self.ui.histogramHost.layout().addWidget(self.histogram_plot)

        def _configure_seismic_plot(self, plot):
            plot.setLabel("bottom", "Номер трассы")
            # Координаты по вертикали хранятся в секундах. PyQtGraph сам
            # подбирает корректный SI-префикс (с, мс, мкс) для подписей оси.
            plot.setLabel("left", "Время", units="s")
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

        def _connect_controls(self):
            self.ui.btnLoadSegy.clicked.connect(self.load_segy_file)
            self.ui.cmbColorMap.currentTextChanged.connect(self.update_colormap)
            self.ui.cmbColorMap.setCurrentText("Seismic")

            self.ui.sbFilterOrder.setRange(1, 10)
            self.ui.sbFilterOrder.setValue(4)
            self.ui.sbFilterOrder.valueChanged.connect(self.update_filter_controls)
            self.ui.cmbFilterType.currentTextChanged.connect(self.update_filter_controls)
            self.ui.btnApplyFilter.clicked.connect(self.apply_filter)
