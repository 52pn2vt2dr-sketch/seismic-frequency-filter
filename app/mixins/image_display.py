"""Отображение сейсмических разрезов, гистограммы и шторки."""

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF

from Worker.image_render_worker import ImageRenderWorker


class ImageDisplayMixin:
        def calculate_display_levels(self, data, percentile=99.0):
            """Рассчитывает симметричный диапазон отображения амплитуд по заданному процентилю абсолютных значений."""
            finite_abs = np.abs(np.asarray(data)[np.isfinite(data)])
            if finite_abs.size == 0:
                raise ValueError("В SEG-Y нет конечных значений амплитуды.")
            limit = float(np.percentile(finite_abs, percentile))
            if not np.isfinite(limit) or limit <= 0:
                limit = float(np.max(finite_abs))
            if limit <= 0:
                limit = 1.0
            return -limit, limit

        def display_seismic_data(self, data, dt_seconds, prepared=None):
            """Сохраняет исходные данные и параметры дискретизации, затем подготавливает графики и гистограмму."""
            self._levels_update_timer.stop()
            self._pending_levels = None
            data = np.asarray(data, dtype=np.float32)
            if data.ndim != 2 or data.size == 0:
                raise ValueError("Ожидается непустой двумерный массив: отсчёты × трассы.")
            if prepared is None and not np.isfinite(data).all():
                raise ValueError("В данных присутствуют NaN или бесконечные значения.")
            if dt_seconds <= 0:
                raise ValueError("Интервал дискретизации должен быть положительным.")

            samples, traces = data.shape
            # Единая физическая система координат: время в секундах.
            # SI-префиксы на оси (мс, мкс и т. п.) выбираются автоматически.
            time_end_s = samples * dt_seconds
            self.image_rect = QRectF(-0.5, 0.0, float(traces), float(time_end_s))
            # Массив уже принадлежит результату фоновой задачи; не копируем
            # большие матрицы повторно в GUI-потоке.
            self.seismic_data = data
            self.filtered_data = data
            self.has_filtered_result = False
            if self.save_button is not None:
                self.save_button.setEnabled(False)
            # Фиксируем опорную амплитуду один раз по исходному набору данных.
            # Она не зависит от процентиля контрастности и не пересчитывается
            # после фильтрации, поэтому шаг цветовой шкалы остаётся постоянным.
            self.dt = float(dt_seconds)
            self.nyquist = 1.0 / (2.0 * self.dt)

            # Статистики и гистограмма готовятся в SegyLoadWorker, не в GUI-потоке.
            levels = prepared["levels"] if prepared else self.calculate_display_levels(self.seismic_data, 99.0)
            self.current_levels = levels
            self._default_levels = tuple(map(float, levels))
            # Амплитудное преобразование в RGBA выполняется фоновым worker.
            for plot in (self.original_plot, self.filtered_plot):
                plot.setXRange(-0.5, traces - 0.5, padding=0)
                plot.setYRange(0.0, time_end_s, padding=0)
            if prepared:
                self._build_amplitude_histogram_from_result(prepared)
            else:
                self._build_amplitude_histogram(self.seismic_data)
            self._update_histogram_limits(levels)
            self.wipe_line.setPos(-0.5 + traces * 0.5)
            self.wipe_line.setVisible(False)
            self.filtered_tag.setVisible(False)
            self.original_tag.setVisible(False)
            self.configure_frequency_controls()
            self.update_filter_controls()
            self._schedule_image_render()

        def _current_lut(self):
            """Возвращает цветовую таблицу выбранной палитры в формате RGBA для преобразования изображения."""
            colormap = self.seismic_colormaps.get(self.ui.cmbColorMap.currentText(), self.seismic_colormaps["Seismic"])
            return colormap.getLookupTable(0.0, 1.0, 256, alpha=True)

        def _schedule_image_render(self):
            """Сохраняет последние данные и параметры отображения для асинхронного преобразования матриц в RGBA."""
            if self.seismic_data is None or self.filtered_data is None:
                return
            self._render_generation += 1
            self._pending_render = (
                self._render_generation, self.seismic_data, self.filtered_data,
                self.current_levels, self._current_lut(),
            )
            self._start_pending_image_render()

        def _start_pending_image_render(self):
            """Запускает отложенное преобразование изображений, если предыдущая задача рендеринга уже завершилась."""
            if self.render_worker is not None or self._pending_render is None:
                return
            generation, original, filtered, levels, lut = self._pending_render
            self._pending_render = None
            worker = ImageRenderWorker(generation, original, filtered, levels, lut)
            self.render_worker = worker
            worker.signals.finished.connect(self._on_image_render_finished)
            worker.signals.error.connect(self._on_image_render_error)
            self.thread_pool.start(worker)

        def _on_image_render_finished(self, generation, original_rgba, filtered_rgba):
            """Принимает готовые RGBA-массивы и обновляет изображения только для текущего поколения данных."""
            self.render_worker = None
            if generation == self._render_generation:
                self._original_rgba = original_rgba
                self._filtered_rgba = filtered_rgba
                # ImageItem получает только готовый RGBA uint8. Явно задаём levels,
                # чтобы PyQtGraph не пытался автоматически интерпретировать float-массив.
                self._set_rgba_image(self.original_image, original_rgba)
                self._set_rgba_image(self.filtered_full_image, filtered_rgba)
                self._set_rgba_image(self.filtered_image, filtered_rgba)
                if self.image_rect is not None:
                    self.original_image.setRect(self.image_rect)
                    self.filtered_full_image.setRect(self.image_rect)
                    self.filtered_image.setRect(self.image_rect)
                self._update_wipe_image()
            self._start_pending_image_render()

        def _on_image_render_error(self, generation, message):
            """Показывает ошибку преобразования изображения и очищает состояние завершившейся задачи рендеринга."""
            self.render_worker = None
            if generation == self._render_generation:
                self.statusBar().showMessage(f"Ошибка подготовки изображения: {message}")
            self._start_pending_image_render()

        def _set_rgba_image(self, image_item, image):
            """Передаёт RGBA-массив в ImageItem с явным форматом и диапазоном значений каналов."""
            rgba = np.asarray(image)
            if rgba.ndim != 3 or rgba.shape[2] != 4:
                raise ValueError("Для отображения требуется RGBA-изображение с четырьмя каналами.")
            if rgba.dtype != np.uint8:
                if not np.isfinite(rgba).all():
                    raise ValueError("Изображение содержит NaN или бесконечные значения.")
                rgba = np.clip(rgba, 0, 255).astype(np.uint8)
            rgba = np.ascontiguousarray(rgba)
            image_item.setImage(
                rgba,
                levels=(0, 255),
                autoLevels=False,
                # Данные уже подготовлены в RGBA uint8 в фоновом потоке.
                # Отключаем динамическое downsample при каждом изменении масштаба:
                # оно повторно вычисляло коэффициенты и создавало лишнюю нагрузку.
                autoDownsample=False,
            )

        def _update_wipe_image(self):
            """Обновляет положение границы шторки, меняя область отсечения уже подготовленного изображения."""
            if self._filtered_rgba is None or self.image_rect is None:
                return
            samples, traces = self._filtered_rgba.shape[:2]
            split = int(round(self.wipe_line.value() + 0.5)) if traces > 1 else traces
            split = max(0, min(traces, split))
            self.filtered_image.set_wipe_split(split, samples)
            self.filtered_tag.setPos(8, 0.08 * self.dt if self.dt else 0.0)
            self.original_tag.setPos(traces - 8, 0.08 * self.dt if self.dt else 0.0)

        def _on_wipe_moved(self):
            """Синхронизирует положение линии сравнения с границей шторки на обработанном разрезе."""
            if self.seismic_data is None:
                return
            traces = self.seismic_data.shape[1]
            x = min(max(float(self.wipe_line.value()), -0.5 + 1), traces - 0.5)
            if abs(x - self.wipe_line.value()) > 1e-6:
                self.wipe_line.blockSignals(True)
                self.wipe_line.setPos(x)
                self.wipe_line.blockSignals(False)
            self._update_wipe_image()

        def _build_amplitude_histogram(self, data, bins=120):
            """Строит гистограмму исходных амплитуд по заранее рассчитанным статистическим данным или массиву."""
            values = np.asarray(data, dtype=np.float64)
            values = values[np.isfinite(values)]
            if values.size == 0:
                self.histogram_plot.clear()
                return
            # Показываем основную массу распределения, не позволяя редким
            # выбросам растягивать ось амплитуд.
            limit = float(np.percentile(np.abs(values), 99.8))
            if not np.isfinite(limit) or limit <= 0:
                limit = float(np.max(np.abs(values)))
            if limit <= 0:
                limit = 1.0
            # Вычисляем минимальный зазор один раз при построении гистограммы,
            # а не сканируем весь SEG-Y при каждом движении мыши.
            self._histogram_min_gap = max(limit * 1e-6, np.finfo(float).eps)
            self._histogram_bounds = (-limit, limit)
            counts, edges = np.histogram(values, bins=int(bins), range=(-limit, limit))
            centers = (edges[:-1] + edges[1:]) * 0.5
            self.histogram_plot.clear()
            self.histogram_bars = pg.BarGraphItem(
                x=centers, height=counts, width=float(edges[1] - edges[0]) * 0.92,
                y0=0, brush=pg.mkBrush(80, 130, 165, 145),
                pen=pg.mkPen(80, 130, 165, 80),
            )
            self.histogram_plot.addItem(self.histogram_bars)
            self.histogram_plot.addItem(self.histogram_region)
            self.histogram_plot.setXRange(-limit, limit, padding=0.02)
            self.histogram_plot.setYRange(0, max(1, int(counts.max() * 1.12)), padding=0)

        def _build_amplitude_histogram_from_result(self, prepared):
            """Создаёт столбцы гистограммы из количества попаданий и границ интервалов, подготовленных Worker."""
            counts = np.asarray(prepared["histogram_counts"])
            edges = np.asarray(prepared["histogram_edges"])
            centers = (edges[:-1] + edges[1:]) * 0.5
            self._histogram_min_gap = float(prepared["histogram_min_gap"])
            self._histogram_bounds = (float(edges[0]), float(edges[-1]))
            self.histogram_plot.clear()
            self.histogram_bars = pg.BarGraphItem(
                x=centers, height=counts, width=float(edges[1] - edges[0]) * 0.92,
                y0=0, brush=pg.mkBrush(80, 130, 165, 145),
                pen=pg.mkPen(80, 130, 165, 80),
            )
            self.histogram_plot.addItem(self.histogram_bars)
            self.histogram_plot.addItem(self.histogram_region)
            limit = max(abs(float(edges[0])), abs(float(edges[-1])))
            self.histogram_plot.setXRange(-limit, limit, padding=0.02)
            self.histogram_plot.setYRange(0, max(1, int(counts.max() * 1.12)), padding=0)

        def _update_histogram_limits(self, levels):
            """Устанавливает допустимые границы и диапазон выделения на гистограмме амплитуд."""
            low, high = sorted((float(levels[0]), float(levels[1])))
            bounds = getattr(self, "_histogram_bounds", (low, high))
            low = max(bounds[0], min(low, bounds[1]))
            high = max(bounds[0], min(high, bounds[1]))
            if high - low < self._histogram_min_gap:
                low, high = bounds
            self._updating_histogram = True
            try:
                self.histogram_region.setBounds(bounds)
                self.histogram_region.setRegion((low, high))
            finally:
                self._updating_histogram = False

        def _on_histogram_region_changed(self):
            """Преобразует новое положение выделенного диапазона в общие уровни контрастности изображений."""
            if self._updating_histogram or self.seismic_data is None:
                return
            bounds = getattr(self, "_histogram_bounds", None)
            if bounds is None:
                return
            low, high = map(float, self.histogram_region.getRegion())
            min_gap = self._histogram_min_gap
            # Дополнительная защита на случай внешнего изменения региона.
            low = max(bounds[0], min(low, bounds[1] - min_gap))
            high = max(low + min_gap, min(high, bounds[1]))
            if high <= low:
                return
            self._pending_levels = (low, high)
            if not self._levels_update_timer.isActive():
                self._levels_update_timer.start()

        def reset_histogram_range(self):
            """Возвращает область гистограммы к исходному диапазону амплитуд текущего файла."""
            if self.seismic_data is None:
                return
            levels = getattr(self, "_default_levels", None)
            if levels is not None:
                self._pending_levels = None
                if self._levels_update_timer.isActive():
                    self._levels_update_timer.stop()
                self._apply_shared_levels(levels)

        def _flush_pending_levels(self):
            """Применяет последнее отложенное изменение контрастности после завершения серии событий перетаскивания."""
            if self._levels_update_timer.isActive():
                self._levels_update_timer.stop()
            levels = self._pending_levels
            self._pending_levels = None
            if levels is not None:
                self._apply_shared_levels(levels)

        def _apply_shared_levels(self, levels):
            """Передаёт единый диапазон амплитуд изображениям и гистограмме, чтобы сохранить одинаковый контраст."""
            low, high = sorted((float(levels[0]), float(levels[1])))
            if not np.isfinite(low) or not np.isfinite(high) or high <= low:
                return
            self.current_levels = (low, high)
            self._update_histogram_limits(self.current_levels)
            self._schedule_image_render()

        def update_colormap(self, name):
            """Обновляет цветовую таблицу и планирует повторное преобразование изображений с выбранной палитрой."""
            colormap = self.seismic_colormaps.get(name)
            if colormap is None:
                return
            self._schedule_image_render()
