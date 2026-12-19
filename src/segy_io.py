"""Чтение и запись SEG-Y с сохранением исходной структуры и заголовков."""
from pathlib import Path
import numpy as np
import segyio


def read_segy(file_path):
    """Читает трассы SEG-Y через segyio и возвращает матрицу отсчёты × трассы, интервал и метаданные."""
    path = Path(file_path)
    with segyio.open(str(path), "r", ignore_geometry=True) as segy_file:
        traces = np.asarray(segy_file.trace.raw[:], dtype=np.float32)
        dt_us = int(segy_file.bin[segyio.BinField.Interval])
        if traces.ndim != 2 or not traces.shape[0] or not traces.shape[1]:
            raise ValueError("SEG-Y не содержит корректной матрицы трасс.")
        if dt_us <= 0:
            raise ValueError("В бинарном заголовке SEG-Y не указан корректный интервал дискретизации.")
        data = traces.T.copy()
        metadata = {
            "trace_count": int(traces.shape[0]),
            "sample_count": int(traces.shape[1]),
            "dt_microseconds": dt_us,
            "file_name": path.name,
        }
    return data, dt_us / 1_000_000.0, metadata


def write_segy(source_path, output_path, data):
    """Записывает обработанные трассы во временный SEG-Y, копирует заголовки и проверяет файл перед заменой."""
    source, destination = Path(source_path), Path(output_path)
    values = np.asarray(data, dtype=np.float32)
    if not source.is_file():
        raise FileNotFoundError(f"Исходный SEG-Y не найден: {source}")
    if values.ndim != 2 or values.size == 0:
        raise ValueError("Для сохранения требуется непустой массив: отсчёты × трассы.")
    if not np.isfinite(values).all():
        raise ValueError("Нельзя сохранить данные, содержащие NaN или бесконечные значения.")
    if source.resolve() == destination.resolve():
        raise ValueError("Путь результата совпадает с исходным файлом.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    if temporary.exists():
        temporary.unlink()

    try:
        with segyio.open(str(source), "r", ignore_geometry=True) as src:
            trace_count = int(src.tracecount)
            sample_count = len(src.samples)
            if values.shape != (sample_count, trace_count):
                raise ValueError(
                    "Размер обработанного массива не совпадает с исходным SEG-Y: "
                    f"ожидалось {(sample_count, trace_count)}, получено {values.shape}."
                )

            spec = segyio.spec()
            spec.tracecount = trace_count
            spec.samples = src.samples
            spec.format = src.format
            spec.endian = "big"
            try:
                spec.ext_headers = int(src.ext_headers)
            except (AttributeError, TypeError, ValueError):
                spec.ext_headers = 0

            with segyio.create(str(temporary), spec) as dst:
                dst.text[0] = src.text[0]
                dst.bin = src.bin
                for text_index in range(1, spec.ext_headers + 1):
                    dst.text[text_index] = src.text[text_index]
                for trace_index in range(trace_count):
                    dst.header[trace_index] = dict(src.header[trace_index])
                    dst.trace[trace_index] = values[:, trace_index]

        # Повторно открываем временный файл и проверяем его структуру.
        with segyio.open(str(temporary), "r", ignore_geometry=True) as check:
            actual_shape = (len(check.samples), int(check.tracecount))
            if actual_shape != values.shape:
                raise IOError(f"Проверка SEG-Y не пройдена: получен размер {actual_shape}, ожидался {values.shape}.")
            if int(check.bin[segyio.BinField.Interval]) <= 0:
                raise IOError("В сохранённом SEG-Y некорректный интервал дискретизации.")
        temporary.replace(destination)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise
    return destination
