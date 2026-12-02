"""Лабораторна робота №6: обробка CSV комунальних показників засобами Python."""

from importlib.metadata import PackageNotFoundError, version

from .analysis import make_summary
from .errors import DataError
from .loader import load_records
from .reporting import format_report, write_report

try:
    __version__ = version("kzp-python-hordiienko")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = [
    "DataError",
    "__version__",
    "format_report",
    "load_records",
    "make_summary",
    "write_report",
]
