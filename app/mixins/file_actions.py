"""Загрузка исходных и сохранение обработанных SEG-Y-файлов."""

from pathlib import Path
from PySide6.QtWidgets import QFileDialog, QMessageBox

from Worker.io_workers import SegyLoadWorker, SegySaveWorker


class FileActionsMixin:
        def load_segy_file(self):
            """Открывает диалог выбора SEG-Y и запускает чтение файла в отдельном QRunnable-потоке."""
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Выберите файл SEG-Y", "", "SEG-Y files (*.sgy *.segy);;All files (*)"
            )
            if not file_path:
                return
            self.ui.btnLoadSegy.setEnabled(False)
            self.ui.btnApplyFilter.setEnabled(False)
            self.save_button.setEnabled(False)
            self.statusBar().showMessage("Чтение SEG-Y и подготовка статистики…")
            worker = SegyLoadWorker(file_path)
            self.load_worker = worker
            generation = self._file_generation
            worker.signals.finished.connect(
                lambda result, path=file_path, token=generation:
                    self._on_load_finished(path, result, token)
            )
            worker.signals.error.connect(
                lambda message, token=generation: self._on_load_error(message, token)
            )
            self.thread_pool.start(worker)

        def _on_load_finished(self, file_path, result, generation=None):
            """Принимает результат фонового чтения, отображает данные и обновляет сведения о загруженном файле."""
            if generation is not None and generation != self._file_generation:
                return
            try:
                self.display_seismic_data(result["data"], result["dt_seconds"], prepared=result)
                self.file_path = file_path
                self.ui.lblFileName.setText(Path(file_path).name)
                self.close_file_button.setEnabled(True)
                metadata = result["metadata"]
                duration = metadata["sample_count"] * result["dt_seconds"]
                self.statusBar().showMessage(
                    f"Загружен {metadata['file_name']}: {metadata['trace_count']} трасс, "
                    f"{metadata['sample_count']} отсчётов, "
                    f"Δt {metadata['dt_microseconds'] / 1000.0:.3f} мс, "
                    f"длительность {duration:.3f} с; Найквист {self.nyquist:.2f} Гц"
                )
            except Exception as exc:
                QMessageBox.critical(self, "Ошибка отображения SEG-Y", str(exc))
            finally:
                self.load_worker = None
                self.ui.btnLoadSegy.setEnabled(True)
                self.ui.btnApplyFilter.setEnabled(self.seismic_data is not None)

        def _on_load_error(self, message, generation=None):
            """Обрабатывает ошибку чтения, разблокирует элементы интерфейса и показывает сообщение пользователю."""
            if generation is not None and generation != self._file_generation:
                return
            self.load_worker = None
            self.ui.btnLoadSegy.setEnabled(True)
            self.ui.btnApplyFilter.setEnabled(self.seismic_data is not None)
            QMessageBox.critical(self, "Ошибка чтения SEG-Y", message)
            self.statusBar().showMessage("Не удалось загрузить SEG-Y.")

        def close_segy_file(self):
            """Очищает данные и графики файла, помечая результаты уже запущенных фоновых задач устаревшими."""
            # Увеличение поколения делает устаревшими результаты уже запущенных
            # загрузки, фильтрации и рендеринга. Qt-потоки не завершаем принудительно:
            # это небезопасно для выполняющегося кода NumPy/SciPy.
            self._file_generation += 1
            if self.filter_worker is not None:
                self.filter_worker.cancel()
            if self.load_worker is not None:
                self.load_worker.cancel()
            self.filter_worker = None
            self.load_worker = None
            self._render_generation += 1
            self._pending_render = None
            self._pending_levels = None
            if self._levels_update_timer.isActive():
                self._levels_update_timer.stop()

            self.seismic_data = None
            self.filtered_data = None
            self.dt = None
            self.nyquist = None
            self.file_path = None
            self.image_rect = None
            self.current_levels = (-1.0, 1.0)
            self._original_rgba = None
            self._filtered_rgba = None
            self.has_filtered_result = False
            self._histogram_bounds = None

            # Удаляем содержимое графиков и служебные отметки, но оставляем
            # сами PlotWidget и интерфейс доступными для следующего файла.
            for image in (self.original_image, self.filtered_image, self.filtered_full_image):
                image.clear()
            self.wipe_line.setVisible(False)
            self.filtered_tag.setVisible(False)
            self.original_tag.setVisible(False)
            self.frequency_plot.clear()
            self.histogram_plot.clear()
            self.histogram_bars = None
            self.histogram_region.setBounds((-1.0, 1.0))
            self.histogram_region.setRegion((-1.0, 1.0))

            self.ui.lblFileName.setText("Файл не выбран")
            self.ui.btnApplyFilter.setEnabled(False)
            self.save_button.setEnabled(False)
            self.close_file_button.setEnabled(False)
            self.ui.btnLoadSegy.setEnabled(True)
            self.statusBar().showMessage("Файл закрыт. Можно открыть другой SEG-Y.")

        def save_filtered_segy(self):
            """Выбирает путь сохранения и запускает фоновую запись обработанных трасс с исходными заголовками."""
            if not self.has_filtered_result or self.filtered_data is None:
                QMessageBox.warning(self, "Нет результата", "Сначала выполните фильтрацию данных.")
                return
            if not self.file_path:
                QMessageBox.warning(self, "Нет исходного файла", "Сначала загрузите исходный SEG-Y.")
                return

            source = Path(self.file_path)
            default_name = f"{source.stem}_filtered.sgy"
            output_path, _ = QFileDialog.getSaveFileName(
                self, "Сохранить обработанный SEG-Y",
                str(source.with_name(default_name)),
                "SEG-Y files (*.sgy *.segy);;All files (*)",
            )
            if not output_path:
                return

            destination = Path(output_path)
            if destination.suffix.lower() not in {".sgy", ".segy"}:
                destination = destination.with_suffix(".sgy")
            try:
                if destination.resolve() == source.resolve():
                    raise ValueError("Нельзя сохранять результат поверх исходного файла. Выберите другое имя.")
                self.save_button.setEnabled(False)
                self.ui.btnLoadSegy.setEnabled(False)
                self.ui.btnApplyFilter.setEnabled(False)
                self.close_file_button.setEnabled(False)
                self.statusBar().showMessage("Сохранение SEG-Y…")
                worker = SegySaveWorker(source, destination, self.filtered_data)
                self.save_worker = worker
                worker.signals.finished.connect(self._on_save_finished)
                worker.signals.error.connect(self._on_save_error)
                self.thread_pool.start(worker)
            except Exception as exc:
                QMessageBox.critical(self, "Ошибка сохранения SEG-Y", str(exc))
                self.statusBar().showMessage("Не удалось сохранить обработанный SEG-Y.")

        def _on_save_finished(self, output_path):
            """Обрабатывает успешное завершение фонового сохранения и восстанавливает доступность элементов интерфейса."""
            self.save_worker = None
            self.ui.btnLoadSegy.setEnabled(True)
            self.ui.btnApplyFilter.setEnabled(self.seismic_data is not None)
            self.close_file_button.setEnabled(self.seismic_data is not None)
            self.save_button.setEnabled(self.has_filtered_result)
            self.statusBar().showMessage(f"Обработанный SEG-Y сохранён: {Path(output_path).name}")
            QMessageBox.information(self, "Сохранение завершено", f"Файл успешно сохранён:\n{output_path}")

        def _on_save_error(self, message):
            """Сообщает об ошибке фонового сохранения и возвращает кнопкам исходное состояние доступности."""
            self.save_worker = None
            self.ui.btnLoadSegy.setEnabled(True)
            self.ui.btnApplyFilter.setEnabled(self.seismic_data is not None)
            self.close_file_button.setEnabled(self.seismic_data is not None)
            self.save_button.setEnabled(self.has_filtered_result)
            QMessageBox.critical(self, "Ошибка сохранения SEG-Y", message)
            self.statusBar().showMessage("Не удалось сохранить обработанный SEG-Y.")
