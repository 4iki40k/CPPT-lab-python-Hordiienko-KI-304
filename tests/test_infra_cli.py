"""Перевірки мінімального CLI навчального пакета."""

import tomllib
from pathlib import Path

import pytest

from kzp_infra import __version__
from kzp_infra.cli import main

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_main_returns_success(capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє успішний код завершення та повідомлення CLI."""
    assert main([]) == 0
    assert capsys.readouterr().out == "Python infrastructure is ready\n"


def test_version_matches_pyproject(capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє, що --version повертає project.version і завершує CLI кодом 0."""
    expected = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]["version"]

    with pytest.raises(SystemExit) as stop:
        main(["--version"])

    assert stop.value.code == 0
    assert __version__ == expected
    assert capsys.readouterr().out == f"kzp-infra {expected}\n"


def test_unknown_argument_is_rejected(capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє код 2 argparse для невідомого аргументу."""
    with pytest.raises(SystemExit) as stop:
        main(["--unknown"])

    assert stop.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err
