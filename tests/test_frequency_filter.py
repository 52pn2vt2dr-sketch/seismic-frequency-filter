import unittest
import numpy as np
from Calculate.frequency_filter import apply_frequency_filter, design_filter, calculate_frequency_response


class FrequencyFilterTests(unittest.TestCase):
    def test_all_filter_types_return_finite_same_shape(self):
        """Проверяет, что все типы фильтра сохраняют форму данных и возвращают конечные значения."""
        rng = np.random.default_rng(42)
        data = rng.normal(size=(512, 4)).astype(np.float32)
        for kind, low, high in (("lowpass", 10, 40), ("highpass", 10, 40), ("bandpass", 10, 40)):
            with self.subTest(kind=kind):
                result = apply_frequency_filter(data, kind, low, high, 4, 200.0)
                self.assertEqual(result.shape, data.shape)
                self.assertEqual(result.dtype, np.float32)
                self.assertTrue(np.isfinite(result).all())

    def test_frequency_response(self):
        """Проверяет размер частотной сетки и конечность рассчитанной амплитудно-частотной характеристики."""
        frequencies, response = calculate_frequency_response("bandpass", 10, 40, 4, 200.0)
        self.assertEqual(len(frequencies), 2048)
        self.assertEqual(len(response), 2048)
        self.assertTrue(np.all(response >= 0))
        self.assertTrue(np.isfinite(response).all())

    def test_invalid_frequency_edges_are_rejected(self):
        """Проверяет, что фильтр отклоняет некорректные частотные границы."""
        invalid = (
            ("lowpass", 10, 0), ("lowpass", 10, 100),
            ("highpass", 0, 40), ("highpass", 100, 40),
            ("bandpass", 20, 10), ("bandpass", 10, 100),
        )
        for kind, low, high in invalid:
            with self.subTest(kind=kind, low=low, high=high):
                with self.assertRaises(ValueError):
                    design_filter(kind, low, high, 4, 200.0)


if __name__ == "__main__":
    unittest.main()
