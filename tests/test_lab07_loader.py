"""Тести перетворення CSV на об'єкти лабораторної роботи №7."""

from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest
from conftest import DATA, HEADER

from kzp_lab07.errors import DataError
from kzp_lab07.loader import build_reading, load_readings, parse_readings, reading_type
from kzp_lab07.models import ElectricityReading, InvalidReadingError, WaterReading


def test_control_file_becomes_objects_of_both_subtypes() -> None:
    """Перевіряє кількість об'єктів, підтипи й значення першого запису."""
    readings = load_readings(DATA / "input.csv")

    assert len(readings) == 7
    assert [type(reading).__name__[0] for reading in readings] == list("EWWEWWE")
    assert readings[0] == ElectricityReading("Електроенергія", date(2026, 9, 1), 120.5, 4.32)
    assert readings[1].meter == "Вода, гаряча"


@pytest.mark.parametrize(
    ("meter", "kind"),
    [
        ("Електроенергія", ElectricityReading),
        ("  електрика ", ElectricityReading),
        ("ЕЛЕКТРОЕНЕРГІЯ, нічна", ElectricityReading),
        ("Вода, гаряча", WaterReading),
        ("вода холодна", WaterReading),
    ],
)
def test_factory_selects_subtype_by_meter(meter: str, kind: type) -> None:
    """Перевіряє вибір підтипу за назвою без урахування регістру й пробілів."""
    assert reading_type(meter) is kind
    assert type(build_reading(meter, date(2026, 9, 1), 1, 1)) is kind


def test_unknown_meter_is_rejected() -> None:
    """Перевіряє, що лічильник без підтипу відхиляється з номером рядка й полем."""
    with pytest.raises(DataError, match="невідомий тип лічильника 'Газ'") as caught:
        parse_readings([HEADER, "Електроенергія,2026-09-01,1,1\n", "Газ,2026-09-01,25,7.96\n"])

    assert (caught.value.row, caught.value.field) == (3, "meter")
    assert isinstance(caught.value.__cause__, ValueError)


def test_model_invariant_becomes_data_error_with_cause() -> None:
    """Перевіряє, що від'ємне значення відхиляє модель, а loader додає рядок і cause."""
    with pytest.raises(DataError) as caught:
        parse_readings([HEADER, "Вода,2026-09-01,1,-98.5\n"])

    assert str(caught.value) == "Рядок 2, поле tariff: не може бути від'ємним"
    assert isinstance(caught.value.__cause__, InvalidReadingError)


def test_header_only_file_is_empty(write_csv: Callable[..., Path]) -> None:
    """Перевіряє правило порожнього входу."""
    assert load_readings(write_csv(HEADER)) == []


def test_completely_empty_file_is_rejected(write_csv: Callable[..., Path]) -> None:
    """Перевіряє файл без заголовка."""
    with pytest.raises(DataError, match="відсутній заголовок"):
        load_readings(write_csv(""))


@pytest.mark.parametrize(
    ("lines", "text"),
    [
        (["meter,date,value\n"], "Рядок 1: відсутні стовпці: tariff"),
        (["meter,date,value,tariff,unit\n"], "Рядок 1: зайві стовпці: unit"),
        ([HEADER, "Вода,2026-09-01,1\n"], "Рядок 2, поле tariff: відсутнє значення в рядку"),
        ([HEADER, "Вода,2026-09-01,1,2,3\n"], "Рядок 2: зайві значення поза заголовком"),
        ([HEADER, "Вода,2026-09-01, ,2\n"], "Рядок 2, поле value: значення порожнє"),
        (
            [HEADER, "Вода,2026-09-01,три,2\n"],
            "Рядок 2, поле value: має бути числом, отримано 'три'",
        ),
        ([HEADER, "Вода,2026-09-01,nan,2\n"], "Рядок 2, поле value: має бути скінченним числом"),
        ([HEADER, "Вода,01.09.2026,1,2\n"], "Рядок 2, поле date: очікується дата"),
        ([HEADER, "Вода,2026-02-30,1,2\n"], "Рядок 2, поле date: неіснуюча календарна дата"),
    ],
)
def test_broken_rows_are_reported(lines: list[str], text: str) -> None:
    """Перевіряє повідомлення для хибного заголовка, значень і дат."""
    with pytest.raises(DataError) as caught:
        parse_readings(lines)

    assert str(caught.value).startswith(text)


def test_duplicates_become_equal_objects() -> None:
    """Перевіряє, що дубльований рядок дає два рівні, але різні об'єкти."""
    first, second = parse_readings([HEADER, *["Вода,2026-09-01,1,2\n"] * 2])

    assert first == second
    assert first is not second


def test_missing_file_keeps_cause(tmp_path: Path) -> None:
    """Перевіряє відсутній файл."""
    with pytest.raises(DataError, match="не вдалося прочитати файл") as caught:
        load_readings(tmp_path / "missing.csv")

    assert isinstance(caught.value.__cause__, FileNotFoundError)


def test_non_utf8_file_is_rejected(tmp_path: Path) -> None:
    """Перевіряє файл не в UTF-8."""
    path = tmp_path / "cp1251.csv"
    path.write_bytes((HEADER + "Вода,2026-09-01,5,7\n").encode("cp1251"))

    with pytest.raises(DataError, match="UTF-8"):
        load_readings(path)
