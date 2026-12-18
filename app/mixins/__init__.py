"""Поведенческие компоненты главного окна, сгруппированные по задачам."""

from .file_actions import FileActionsMixin
from .filter_controls import FilterControlsMixin
from .image_display import ImageDisplayMixin
from .plot_setup import PlotSetupMixin

__all__ = [
    "FileActionsMixin",
    "FilterControlsMixin",
    "ImageDisplayMixin",
    "PlotSetupMixin",
]
