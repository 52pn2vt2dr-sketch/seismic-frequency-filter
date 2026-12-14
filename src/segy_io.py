"""Чтение SEG-Y; алгоритмы обработки и GUI от этого модуля не зависят."""

from pathlib import Path

import numpy as np
import segyio


def read_segy(file_path):
    """Читает SEG-Y и возвращает (samples × traces, dt_seconds, metadata)."""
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
