"""Ввод и вывод геофизических файлов."""

from .segy_io import read_segy, write_segy

__all__ = ["read_segy", "write_segy"]
