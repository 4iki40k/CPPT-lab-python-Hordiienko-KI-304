"""Мінімальний пакет для перевірки Python-інфраструктури."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("kzp-python-hordiienko")
except PackageNotFoundError:
    __version__ = "0.1.0"
