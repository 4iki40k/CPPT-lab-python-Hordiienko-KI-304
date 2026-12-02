"""Тести формування й запису звіту лабораторної роботи №6."""

from pathlib import Path

from conftest import DATA

from kzp_lab06.analysis import make_summary
from kzp_lab06.cli import build_report
from kzp_lab06.reporting import format_report, write_report

EXPECTED_REPORT = """\
Комунальні показники — варіант 9
Записів: 7
Поріг споживання: 50.00
Понад поріг: 2
  Електроенергія (2026-09-01): 120.50
  Електроенергія (2026-10-01): 133.25
Сума понад поріг: 253.75
Вартість понад поріг: 1096.20
Лічильники (3): Вода, гаряча; Вода, холодна; Електроенергія
Споживання за лічильниками:
  Вода, гаряча: 3.20
  Вода, холодна: 13.90
  Електроенергія: 303.75
Вартість за лічильниками:
  Вода, гаряча: 315.20
  Вода, холодна: 499.57
  Електроенергія: 1312.20
Загальна вартість споживання: 2126.97
Найбільший показник: Електроенергія (2026-10-01): 133.25
"""

EXPECTED_EMPTY_REPORT = """\
Комунальні показники — варіант 9
Записів: 0
Поріг споживання: 50.00
Понад поріг: 0
Лічильники (0): немає даних
Споживання за лічильниками: немає даних
Вартість за лічильниками: немає даних
Загальна вартість споживання: 0.00
Найбільший показник: немає даних
"""


def test_full_report_for_control_file() -> None:
    """Перевіряє повний текст звіту для контрольного CSV."""
    assert build_report(DATA / "input.csv") == EXPECTED_REPORT


def test_report_for_header_only_file() -> None:
    """Перевіряє звіт для CSV лише із заголовком без метрик."""
    assert format_report(make_summary([])) == EXPECTED_EMPTY_REPORT


def test_report_does_not_depend_on_row_order(tmp_path: Path) -> None:
    """Перевіряє, що перестановка рядків CSV не змінює звіт."""
    header, *rows = (DATA / "input.csv").read_text(encoding="utf-8").splitlines(keepends=True)
    reversed_csv = tmp_path / "reversed.csv"
    reversed_csv.write_text(header + "".join(reversed(rows)), encoding="utf-8")

    assert build_report(reversed_csv) == EXPECTED_REPORT


def test_write_report_creates_directories_and_uses_utf8_lf(tmp_path: Path) -> None:
    """Перевіряє створення каталогів, UTF-8 і LF у записаному файлі."""
    output = tmp_path / "nested" / "dir" / "report.txt"

    write_report(output, "Готово\nДругий рядок\n")

    assert output.read_bytes() == "Готово\nДругий рядок\n".encode()


def test_write_report_overwrites_existing_file(tmp_path: Path) -> None:
    """Перевіряє, що коротший звіт повністю замінює старий файл."""
    output = tmp_path / "report.txt"
    write_report(output, "довгий старий текст\n" * 10)

    write_report(output, "новий\n")

    assert output.read_text(encoding="utf-8") == "новий\n"
