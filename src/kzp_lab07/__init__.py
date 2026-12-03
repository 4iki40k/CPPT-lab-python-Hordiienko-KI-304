"""Лабораторна робота №7: об'єктно-орієнтована обробка комунальних показників."""

from importlib.metadata import PackageNotFoundError, version

from .analysis import make_summary
from .errors import DataError
from .loader import load_readings
from .models import (
    Billable,
    ElectricityReading,
    MeterTotal,
    Reading,
    ReadingSummary,
    WaterReading,
)
from .reporting import SafeReportWriter, format_report, write_report

try:
    __version__ = version("kzp-python-hordiienko")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = [
    "Billable",
    "DataError",
    "ElectricityReading",
    "MeterTotal",
    "Reading",
    "ReadingSummary",
    "SafeReportWriter",
    "WaterReading",
    "__version__",
    "format_report",
    "load_readings",
    "make_summary",
    "write_report",
]
