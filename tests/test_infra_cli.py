"""Перевірки мінімального CLI навчального пакета."""

from kzp_infra.cli import main


def test_main_returns_success() -> None:
    """Перевіряє успішний код завершення CLI."""
    assert main([]) == 0
