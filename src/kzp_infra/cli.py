"""Мінімальний командний інтерфейс пакета."""

from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:
    """Повертає успішний код завершення мінімального CLI."""
    del argv
    print("Python infrastructure is ready")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
