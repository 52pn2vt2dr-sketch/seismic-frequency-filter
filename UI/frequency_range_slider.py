"""Двухпозиционный ползунок для задания диапазона частот."""

from PySide6.QtCore import Qt, Signal, QPointF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class FrequencyRangeSlider(QWidget):
    """Ползунок с двумя независимыми маркерами: нижняя и верхняя частоты."""

    valuesChanged = Signal(int, int)

    def __init__(self, parent=None):
        """Инициализирует объект и его состояние, затем настраивает базовый класс или рабочие параметры."""
        super().__init__(parent)
        self._minimum = 1
        self._maximum = 100
        self._low = 10
        self._high = 40
        self._active_handle = None
        self._mode = "bandpass"
        self._enabled_handles = {"low", "high"}
        self._drag_start_x = None
        self._drag_start_low = None
        self._drag_start_high = None
        self.setMinimumHeight(30)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def setRange(self, minimum, maximum):
        """Устанавливает минимальную и максимальную частоты и ограничивает текущие значения новым диапазоном."""
        minimum, maximum = int(minimum), int(maximum)
        if maximum <= minimum:
            maximum = minimum + 1
        self._minimum, self._maximum = minimum, maximum
        self.setValues(self._low, self._high)
        self.update()

    def setValues(self, low, high):
        """Ограничивает нижнюю и верхнюю частоты допустимыми пределами и отправляет сигнал при изменении."""
        low = max(self._minimum, min(int(low), self._maximum - 1))
        high = max(low + 1, min(int(high), self._maximum))
        changed = (low, high) != (self._low, self._high)
        self._low, self._high = low, high
        self.update()
        if changed:
            self.valuesChanged.emit(self._low, self._high)

    def values(self):
        """Возвращает текущую пару нижней и верхней частот ползунка."""
        return self._low, self._high

    def setMode(self, mode):
        """Выбирает активные маркеры ползунка и фиксирует неиспользуемую границу на краю диапазона."""
        mode = str(mode).lower()
        if mode not in {"highpass", "lowpass", "bandpass"}:
            mode = "bandpass"
        self._mode = mode
        if mode == "highpass":
            self._enabled_handles = {"low"}
            self.setValues(self._low, self._maximum)
        elif mode == "lowpass":
            self._enabled_handles = {"high"}
            self.setValues(self._minimum, self._high)
        else:
            self._enabled_handles = {"low", "high"}
            # При возврате к полосовому режиму сохраняем текущие границы,
            # если они образуют корректный диапазон.
        self.update()

    def _track(self):
        """Возвращает координаты левого и правого концов дорожки с отступами от краёв виджета."""
        return 10.0, max(11.0, self.width() - 10.0)

    def _x_for_value(self, value):
        """Преобразует частоту в горизонтальную координату пропорционально ширине дорожки."""
        left, right = self._track()
        fraction = (value - self._minimum) / (self._maximum - self._minimum)
        return left + fraction * (right - left)

    def _value_for_x(self, x):
        """Преобразует координату мыши в ближайшее целочисленное значение частоты с ограничением диапазона."""
        left, right = self._track()
        fraction = max(0.0, min(1.0, (x - left) / (right - left)))
        return round(self._minimum + fraction * (self._maximum - self._minimum))

    def paintEvent(self, event):
        """Рисует дорожку, выбранный интервал и два маркера с учётом активного режима фильтра."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, right = self._track()
        y = self.height() / 2
        x_low, x_high = self._x_for_value(self._low), self._x_for_value(self._high)
        painter.setPen(QPen(QColor(170, 170, 170), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(left, y), QPointF(right, y))
        painter.setPen(QPen(QColor(40, 125, 190), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(x_low, y), QPointF(x_high, y))
        for handle, x in (("low", x_low), ("high", x_high)):
            enabled = handle in self._enabled_handles
            painter.setPen(QPen(QColor(25, 90, 145) if enabled else QColor(145, 145, 145), 1))
            painter.setBrush(QColor(245, 248, 250) if enabled else QColor(205, 205, 205))
            painter.drawEllipse(QPointF(x, y), 7, 7)
        painter.end()

    def mousePressEvent(self, event):
        """Определяет выбранный маркер или весь диапазон по позиции нажатия левой кнопки мыши."""
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = event.position().x()
        low_x = self._x_for_value(self._low)
        high_x = self._x_for_value(self._high)
        low_distance = abs(x - low_x)
        high_distance = abs(x - high_x)

        # Сначала выбираем маркеры, если пользователь нажал рядом с ними.
        if min(low_distance, high_distance) <= 11:
            nearest = "low" if low_distance <= high_distance else "high"
            other = "high" if nearest == "low" else "low"
            self._active_handle = nearest if nearest in self._enabled_handles else other
            if self._active_handle in self._enabled_handles:
                self._move_handle(x)
            else:
                self._active_handle = None
        # Перемещение всего диапазона доступно только в полосовом режиме.
        elif self._mode == "bandpass" and low_x < x < high_x:
            self._active_handle = "range"
            self._drag_start_x = x
            self._drag_start_low = self._low
            self._drag_start_high = self._high
        else:
            # На свободной части дорожки выбираем ближайшую активную границу.
            candidates = [(low_distance, "low"), (high_distance, "high")]
            candidates = [(distance, handle) for distance, handle in candidates
                          if handle in self._enabled_handles]
            if candidates:
                self._active_handle = min(candidates)[1]
                self._move_handle(x)

    def mouseMoveEvent(self, event):
        """Перемещает активную границу или весь интервал, удерживая значения внутри допустимого диапазона."""
        if self._active_handle and event.buttons() & Qt.MouseButton.LeftButton:
            x = event.position().x()
            if self._active_handle == "range":
                delta = self._value_for_x(x) - self._value_for_x(self._drag_start_x)
                width = self._drag_start_high - self._drag_start_low
                low = self._drag_start_low + delta
                low = max(self._minimum, min(low, self._maximum - width))
                self.setValues(low, low + width)
            elif self._active_handle in self._enabled_handles:
                self._move_handle(x)

    def mouseReleaseEvent(self, event):
        """Завершает перетаскивание и очищает сведения об активном маркере и начальной позиции."""
        self._active_handle = None
        self._drag_start_x = None
        self._drag_start_low = None
        self._drag_start_high = None

    def _move_handle(self, x):
        """Перемещает выбранную границу и не позволяет ей пересечь противоположную границу интервала."""
        value = self._value_for_x(x)
        if self._active_handle == "low":
            self.setValues(min(value, self._high - 1), self._high)
        elif self._active_handle == "high":
            self.setValues(self._low, max(value, self._low + 1))
