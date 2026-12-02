"""Командний інтерфейс навчального пакета."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from . import __version__


def build_parser() -> argparse.ArgumentParser:
    """Створює парсер аргументів командного рядка."""
    parser = argparse.ArgumentParser(
        prog="kzp-infra",
        description="Перевірка Python-інфраструктури",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Розбирає аргументи та повертає код завершення програми."""
    build_parser().parse_args(argv)
    print("Python infrastructure is ready")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
