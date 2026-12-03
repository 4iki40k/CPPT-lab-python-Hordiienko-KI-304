"""Тести командного інтерфейсу лабораторної роботи №7."""

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import DATA, HEADER, ROOT
from test_lab06_reporting import EXPECTED_REPORT

from kzp_lab07 import __version__
from kzp_lab07.cli import main


def test_success_writes_file_and_prints_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє код 0, файл звіту та однаковий текст у консолі."""
    output = tmp_path / "out" / "summary.txt"

    assert main([str(DATA / "input.csv"), str(output)]) == 0

    assert output.read_text(encoding="utf-8") == EXPECTED_REPORT
    assert capsys.readouterr().out == EXPECTED_REPORT


def test_threshold_option_can_select_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє --threshold і порожній результат відбору."""
    assert main([str(DATA / "input.csv"), str(tmp_path / "r.txt"), "--threshold", "200"]) == 0

    out = capsys.readouterr().out
    assert "Поріг споживання: 200.00\nПонад поріг: 0\nСума понад поріг: 0.00\n" in out


def test_broken_csv_returns_data_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє код 1 і повідомлення в stderr для пошкодженого CSV без файлу звіту."""
    output = tmp_path / "summary.txt"

    assert main([str(DATA / "broken.csv"), str(output)]) == 1

    captured = capsys.readouterr()
    assert captured.err == "Помилка даних: Рядок 3, поле value: має бути числом, отримано 'три'\n"
    assert captured.out == ""
    assert not output.exists()


def test_missing_input_returns_data_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє код 1 для відсутнього вхідного файлу."""
    assert main([str(tmp_path / "missing.csv"), str(tmp_path / "r.txt")]) == 1
    assert "не вдалося прочитати файл" in capsys.readouterr().err


def test_unwritable_output_returns_error(
    write_csv: Callable[..., Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє код 1, якщо замість файла звіту вказано каталог."""
    source = write_csv(HEADER)

    assert main([str(source), str(tmp_path)]) == 1
    assert "Не вдалося записати звіт" in capsys.readouterr().err


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["only-input.csv"],
        ["a.csv", "b.txt", "--threshold", "abc"],
        ["a.csv", "b.txt", "--threshold", "nan"],
        ["a.csv", "b.txt", "--unknown"],
    ],
)
def test_wrong_arguments_return_two(argv: list[str]) -> None:
    """Перевіряє код 2 argparse для неправильних аргументів."""
    with pytest.raises(SystemExit) as stop:
        main(argv)

    assert stop.value.code == 2


def test_same_input_and_output_is_rejected(capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє, що вхідний CSV не можна перезаписати звітом."""
    source = str(DATA / "input.csv")
    with pytest.raises(SystemExit) as stop:
        main([source, source])

    assert stop.value.code == 2
    assert "різними файлами" in capsys.readouterr().err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє ключ --version."""
    with pytest.raises(SystemExit) as stop:
        main(["--version"])

    assert stop.value.code == 0
    assert capsys.readouterr().out == f"kzp-lab07 {__version__}\n"


def _run_module(*args: str) -> subprocess.CompletedProcess[bytes]:
    """Запускає python -m kzp_lab07.cli в окремому процесі."""
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    return subprocess.run(
        [sys.executable, "-m", "kzp_lab07.cli", *args], capture_output=True, env=env, check=False
    )


def test_module_entry_point_success_and_error(tmp_path: Path) -> None:
    """Перевіряє запуск модуля як програми: UTF-8 у stdout/stderr і коди завершення."""
    ok = _run_module(str(DATA / "input.csv"), str(tmp_path / "r.txt"))
    failed = _run_module(str(DATA / "broken.csv"), str(tmp_path / "x.txt"))

    assert ok.returncode == 0
    assert ok.stdout.decode("utf-8").replace("\r\n", "\n") == EXPECTED_REPORT
    assert failed.returncode == 1
    assert "Рядок 3, поле value" in failed.stderr.decode("utf-8")


def test_import_does_not_run_cli() -> None:
    """Перевіряє, що імпорт модуля cli не запускає програму."""
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run(
        [sys.executable, "-c", "import kzp_lab07.cli"], capture_output=True, env=env, check=False
    )

    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")
