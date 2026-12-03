"""Командний інтерфейс лабораторної роботи №7.

Коди завершення: 0 — звіт записано; 1 — помилка даних або файлу;
2 — неправильні аргументи командного рядка.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .analysis import DEFAULT_THRESHOLD, make_summary
from .errors import DataError
from .loader import load_readings
from .reporting import format_report, write_report

EXIT_OK = 0
EXIT_DATA_ERROR = 1


def _finite_float(text: str) -> float:
    """Перетворює аргумент порога на скінченне число."""
    try:
        value = float(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"поріг має бути числом: {text!r}") from error
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError(f"поріг має бути скінченним числом: {text!r}")
    return value


def build_parser() -> argparse.ArgumentParser:
    """Створює парсер аргументів командного рядка."""
    parser = argparse.ArgumentParser(
        prog="kzp-lab07",
        description="Звіт за CSV комунальних показників (варіант 9)",
    )
    parser.add_argument("input_csv", type=Path, help="вхідний CSV meter,date,value,tariff")
    parser.add_argument("output_report", type=Path, help="вихідний текстовий звіт")
    parser.add_argument(
        "--threshold",
        type=_finite_float,
        default=DEFAULT_THRESHOLD,
        help=f"поріг відбору value > threshold (типово {DEFAULT_THRESHOLD})",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _use_utf8(stream: object) -> None:
    """Перемикає стандартний потік на UTF-8, якщо він це підтримує."""
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")


def build_report(input_csv: Path, threshold: float = DEFAULT_THRESHOLD) -> str:
    """Читає CSV і повертає текст звіту."""
    readings = load_readings(input_csv)
    summary = make_summary(
        readings,
        "value",
        "cost",
        threshold=threshold,
        value="Сума понад поріг",
        cost="Вартість понад поріг",
    )
    return format_report(summary)


def main(argv: Sequence[str] | None = None) -> int:
    """Обробляє аргументи, будує звіт, записує його у файл і виводить у консоль."""
    _use_utf8(sys.stdout)
    _use_utf8(sys.stderr)
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.input_csv.resolve() == args.output_report.resolve():
        parser.error("вхідний CSV і вихідний звіт мають бути різними файлами")

    try:
        text = build_report(args.input_csv, args.threshold)
    except DataError as error:
        print(f"Помилка даних: {error}", file=sys.stderr)
        return EXIT_DATA_ERROR
    try:
        write_report(args.output_report, text)
    except OSError as error:
        print(f"Не вдалося записати звіт {args.output_report}: {error}", file=sys.stderr)
        return EXIT_DATA_ERROR
    print(text, end="")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
