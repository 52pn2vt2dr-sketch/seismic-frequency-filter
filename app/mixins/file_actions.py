"""Загрузка исходных и сохранение обработанных SEG-Y-файлов."""

from pathlib import Path
from PySide6.QtWidgets import QFileDialog, QMessageBox

from Worker.io_workers import SegyLoadWorker, SegySaveWorker


class FileActionsMixin:
        def load_segy_file(self):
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
            worker.signals.finished.connect(lambda result, path=file_path: self._on_load_finished(path, result))
            worker.signals.error.connect(self._on_load_error)
            self.thread_pool.start(worker)

        def _on_load_finished(self, file_path, result):
            try:
                self.display_seismic_data(result["data"], result["dt_seconds"], prepared=result)
                self.file_path = file_path
                self.ui.lblFileName.setText(Path(file_path).name)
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

        def _on_load_error(self, message):
            self.load_worker = None
            self.ui.btnLoadSegy.setEnabled(True)
            self.ui.btnApplyFilter.setEnabled(self.seismic_data is not None)
            QMessageBox.critical(self, "Ошибка чтения SEG-Y", message)
            self.statusBar().showMessage("Не удалось загрузить SEG-Y.")

        def save_filtered_segy(self):
            """Сохраняет обработанные трассы, копируя заголовки исходного SEG-Y."""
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
            self.save_worker = None
            self.ui.btnLoadSegy.setEnabled(True)
            self.ui.btnApplyFilter.setEnabled(self.seismic_data is not None)
            self.save_button.setEnabled(self.has_filtered_result)
            self.statusBar().showMessage(f"Обработанный SEG-Y сохранён: {Path(output_path).name}")
            QMessageBox.information(self, "Сохранение завершено", f"Файл успешно сохранён:\n{output_path}")

        def _on_save_error(self, message):
            self.save_worker = None
            self.ui.btnLoadSegy.setEnabled(True)
            self.ui.btnApplyFilter.setEnabled(self.seismic_data is not None)
            self.save_button.setEnabled(self.has_filtered_result)
            QMessageBox.critical(self, "Ошибка сохранения SEG-Y", message)
            self.statusBar().showMessage("Не удалось сохранить обработанный SEG-Y.")
