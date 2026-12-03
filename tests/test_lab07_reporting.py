"""Тести звіту й контекстного менеджера запису лабораторної роботи №7."""

from pathlib import Path

import pytest
from conftest import DATA
from test_lab06_reporting import EXPECTED_EMPTY_REPORT, EXPECTED_REPORT

from kzp_lab07.analysis import make_summary
from kzp_lab07.cli import build_report
from kzp_lab07.reporting import SafeReportWriter, format_report, write_report


def test_full_report_is_unchanged_from_lab06() -> None:
    """Перевіряє повний текст звіту ЛР7 проти зафіксованого звіту ЛР6."""
    assert build_report(DATA / "input.csv") == EXPECTED_REPORT


def test_empty_report_is_unchanged_from_lab06() -> None:
    """Перевіряє звіт порожнього набору."""
    assert format_report(make_summary([])) == EXPECTED_EMPTY_REPORT


def test_write_report_uses_utf8_lf_and_creates_directories(tmp_path: Path) -> None:
    """Перевіряє UTF-8, LF і створення каталогу."""
    output = tmp_path / "a" / "b" / "report.txt"

    write_report(output, "Звіт\n")

    assert output.read_bytes() == "Звіт\n".encode()
    assert [path.name for path in output.parent.iterdir()] == ["report.txt"]


def test_writer_replaces_existing_report(tmp_path: Path) -> None:
    """Перевіряє повну заміну старого звіту коротшим."""
    output = tmp_path / "report.txt"
    output.write_text("старий\n" * 20, encoding="utf-8")

    with SafeReportWriter(output) as target:
        target.write("новий\n")

    assert output.read_text(encoding="utf-8") == "новий\n"


def test_writer_closes_file_and_keeps_old_report_on_exception(tmp_path: Path) -> None:
    """Перевіряє закриття файла, видалення тимчасового і збереження старого звіту при винятку."""
    output = tmp_path / "report.txt"
    output.write_text("старий звіт\n", encoding="utf-8")
    writer = SafeReportWriter(output)

    with pytest.raises(RuntimeError, match="збій"), writer as target:
        target.write("напівзаписаний")
        raise RuntimeError("збій")

    assert target.closed
    assert output.read_text(encoding="utf-8") == "старий звіт\n"
    assert not writer.temporary.exists()


def test_writer_does_not_create_report_on_exception(tmp_path: Path) -> None:
    """Перевіряє, що при винятку новий файл звіту не з'являється."""
    output = tmp_path / "report.txt"

    with pytest.raises(ValueError), SafeReportWriter(output) as target:
        target.write("x")
        raise ValueError

    assert list(tmp_path.iterdir()) == []


def test_writer_cleans_up_when_target_is_directory(tmp_path: Path) -> None:
    """Перевіряє OSError і відсутність тимчасового файла, якщо ціль — каталог."""
    target_dir = tmp_path / "report.txt"
    target_dir.mkdir()

    with pytest.raises(OSError):
        write_report(target_dir, "текст\n")

    assert [path.name for path in tmp_path.iterdir()] == ["report.txt"]
