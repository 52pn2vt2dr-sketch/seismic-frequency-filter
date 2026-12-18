"""Главное окно приложения: инициализация и координация компонентов."""

from PySide6.QtCore import QThreadPool, QTimer
from PySide6.QtWidgets import QMainWindow
import numpy as np
import pyqtgraph as pg

from app.main_window import Ui_MainWindow
from app.mixins.file_actions import FileActionsMixin
from app.mixins.filter_controls import FilterControlsMixin
from app.mixins.image_display import ImageDisplayMixin
from app.mixins.plot_setup import PlotSetupMixin


class MainWindow(PlotSetupMixin, ImageDisplayMixin, FilterControlsMixin, FileActionsMixin, QMainWindow):
    """Основное окно фильтратора сейсмических данных."""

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
        self.filter_worker = None
        self.load_worker = None
        self.save_worker = None
        self.render_worker = None
        self._pending_render = None
        self._render_generation = 0
        self._original_rgba = None
        self._filtered_rgba = None
        self.has_filtered_result = False
        self._updating_histogram = False
        self._histogram_min_gap = 1e-12
        self._pending_levels = None
        self._levels_update_timer = QTimer(self)
        self._levels_update_timer.setSingleShot(True)
        self._levels_update_timer.setInterval(40)
        self._levels_update_timer.timeout.connect(self._flush_pending_levels)
        self.save_button = None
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
        self._create_save_button()
        self._create_frequency_range_slider()
        self._connect_controls()

    def update_frequency_range(self, low, high):
        self.ui.lblLowFreqValue.setText(f"{low} Гц")
        self.ui.lblHighFreqValue.setText(f"{high} Гц")
        self.update_filter_controls()
