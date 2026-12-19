"""Алгоритмы цифровой частотной фильтрации сейсмических данных."""

import numpy as np
from scipy.signal import butter, sosfiltfilt, sosfreqz


def design_filter(filter_type, low_cutoff, high_cutoff, order, sampling_rate):
    """Проектирует фильтр Баттерворта выбранного типа и возвращает секции второго порядка (SOS)."""
    if not np.isfinite(sampling_rate) or sampling_rate <= 0:
        raise ValueError("Частота дискретизации должна быть положительной.")
    if not isinstance(order, int) or not 1 <= order <= 10:
        raise ValueError("Порядок фильтра должен быть от 1 до 10.")

    nyquist = sampling_rate / 2.0
    kind = filter_type.lower().replace("-", "").replace("_", "")

    if kind in {"highpass", "высокочастотный"}:
        if not 0 < low_cutoff < nyquist:
            raise ValueError(f"Частота среза должна быть между 0 и {nyquist:g} Гц.")
        return butter(order, low_cutoff, btype="highpass", fs=sampling_rate, output="sos")

    if kind in {"lowpass", "низкочастотный"}:
        if not 0 < high_cutoff < nyquist:
            raise ValueError(f"Частота среза должна быть между 0 и {nyquist:g} Гц.")
        return butter(order, high_cutoff, btype="lowpass", fs=sampling_rate, output="sos")

    if kind in {"bandpass", "полосовой"}:
        if not 0 < low_cutoff < high_cutoff < nyquist:
            raise ValueError(
                "Для Band-Pass необходимо: 0 < нижняя частота < верхняя частота "
                f"< частота Найквиста ({nyquist:g} Гц)."
            )
        return butter(
            order, (low_cutoff, high_cutoff), btype="bandpass",
            fs=sampling_rate, output="sos"
        )

    raise ValueError(f"Неизвестный тип фильтра: {filter_type}")


def apply_frequency_filter(data, filter_type, low_cutoff, high_cutoff, order, sampling_rate):
    """Применяет фильтр прямым и обратным проходом вдоль временной оси каждой трассы."""
    array = np.asarray(data, dtype=np.float64)
    if array.ndim != 2:
        raise ValueError("Ожидается двумерный массив: отсчёты × трассы.")
    if array.shape[0] < 16:
        raise ValueError("Слишком мало временных отсчётов для устойчивой фильтрации.")
    if not np.isfinite(array).all():
        raise ValueError("В данных есть NaN или бесконечные значения.")

    sos = design_filter(filter_type, low_cutoff, high_cutoff, order, sampling_rate)
    try:
        result = sosfiltfilt(sos, array, axis=0)
    except ValueError as exc:
        raise ValueError(f"Не удалось выполнить фильтрацию: {exc}") from exc
    return result.astype(np.float32)


def calculate_frequency_response(filter_type, low_cutoff, high_cutoff, order, sampling_rate, points=2048):
    """Вычисляет частотную сетку и модуль АЧХ фильтра через scipy.signal.sosfreqz."""
    sos = design_filter(filter_type, low_cutoff, high_cutoff, order, sampling_rate)
    frequencies, response = sosfreqz(sos, worN=points, fs=sampling_rate)
    return frequencies, np.abs(response)
