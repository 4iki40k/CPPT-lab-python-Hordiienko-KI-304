"""Тести читання й перетворення CSV лабораторної роботи №6."""

from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest
from conftest import DATA, HEADER

from kzp_lab06.errors import DataError
from kzp_lab06.loader import load_records, parse_records


def test_control_file_is_loaded_with_types() -> None:
    """Перевіряє кількість записів і типи полів контрольного CSV."""
    records = load_records(DATA / "input.csv")

    assert len(records) == 7
    assert records[0] == {
        "meter": "Електроенергія",
        "date": date(2026, 9, 1),
        "value": 120.5,
        "tariff": 4.32,
    }
    assert all(isinstance(record["value"], float) for record in records)


def test_text_with_comma_is_one_field() -> None:
    """Перевіряє, що кома в лапках є частиною назви лічильника."""
    records = parse_records([HEADER, '"Вода, гаряча",2026-09-01,3.2,98.5\n'])

    assert records[0]["meter"] == "Вода, гаряча"
    assert records[0]["tariff"] == 98.5


def test_fields_are_normalized() -> None:
    """Перевіряє обрізання пробілів у полях і заголовку та цілі числа."""
    records = parse_records([" meter , date ,value,tariff\n", "  Газ ,2026-09-01 , 5 ,7\n"])

    assert records == [{"meter": "Газ", "date": date(2026, 9, 1), "value": 5.0, "tariff": 7.0}]


def test_header_only_file_is_empty_dataset(write_csv: Callable[..., Path]) -> None:
    """Перевіряє правило: лише заголовок — коректний порожній набір."""
    assert load_records(write_csv(HEADER)) == []


def test_completely_empty_file_is_rejected(write_csv: Callable[..., Path]) -> None:
    """Перевіряє, що файл без заголовка відхиляється."""
    with pytest.raises(DataError, match="відсутній заголовок") as caught:
        load_records(write_csv(""))

    assert caught.value.row == 1


def test_blank_lines_are_skipped_and_line_numbers_kept() -> None:
    """Перевіряє, що порожні рядки пропускаються, а номер рядка помилки фізичний."""
    with pytest.raises(DataError) as caught:
        parse_records([HEADER, "\n", "Газ,2026-09-01,5,7\n", "\n", "Газ,2026-09-02,x,7\n"])

    assert caught.value.row == 5


def test_duplicates_are_kept() -> None:
    """Перевіряє, що дубльовані рядки не відкидаються loader-ом."""
    row = "Газ,2026-09-01,5,7\n"

    assert len(parse_records([HEADER, row, row])) == 2


@pytest.mark.parametrize(
    ("header", "message"),
    [
        ("meter,date,value\n", "відсутні стовпці: tariff"),
        ("meter,date,tariff,amount\n", "відсутні стовпці: value"),
        ("meter,date,value,tariff,unit\n", "зайві стовпці: unit"),
        ("meter,date,value,value,tariff\n", "повторені стовпці: value"),
        ("meter;date;value;tariff\n", "відсутні стовпці"),
    ],
)
def test_wrong_header_is_rejected(header: str, message: str) -> None:
    """Перевіряє відсутній, зайвий, повторений стовпець і чужий роздільник."""
    with pytest.raises(DataError, match=message) as caught:
        parse_records([header])

    assert caught.value.row == 1


def test_missing_value_in_short_row() -> None:
    """Перевіряє рядок, у якому бракує значення останнього поля."""
    with pytest.raises(DataError) as caught:
        parse_records([HEADER, "Газ,2026-09-01,5\n"])

    assert (caught.value.row, caught.value.field) == (2, "tariff")
    assert str(caught.value) == "Рядок 2, поле tariff: відсутнє значення в рядку"


def test_extra_values_are_rejected() -> None:
    """Перевіряє рядок із більшою кількістю значень, ніж у заголовку."""
    with pytest.raises(DataError, match="зайві значення") as caught:
        parse_records([HEADER, "Газ,2026-09-01,5,7,9\n"])

    assert caught.value.row == 2


@pytest.mark.parametrize("field", ["meter", "date", "value", "tariff"])
def test_empty_value_is_rejected(field: str) -> None:
    """Перевіряє порожнє значення кожного обов'язкового поля."""
    values = {"meter": "Газ", "date": "2026-09-01", "value": "5", "tariff": "7"}
    values[field] = "  "
    line = ",".join(values[name] for name in ("meter", "date", "value", "tariff")) + "\n"

    with pytest.raises(DataError, match="значення порожнє") as caught:
        parse_records([HEADER, line])

    assert caught.value.field == field


@pytest.mark.parametrize("bad", ["три", '"98,5"', "1.2.3"])
def test_bad_number_keeps_cause(bad: str) -> None:
    """Перевіряє хибне число: номер рядка, поле й першопричину ValueError."""
    with pytest.raises(DataError, match="має бути числом") as caught:
        parse_records([HEADER, "Газ,2026-09-01,5,7\n", f"Газ,2026-09-02,{bad},7\n"])

    assert (caught.value.row, caught.value.field) == (3, "value")
    assert isinstance(caught.value.__cause__, ValueError)


@pytest.mark.parametrize("bad", ["nan", "inf", "-inf"])
def test_non_finite_number_is_rejected(bad: str) -> None:
    """Перевіряє, що NaN і нескінченність не приймаються."""
    with pytest.raises(DataError, match="скінченним"):
        parse_records([HEADER, f"Газ,2026-09-01,5,{bad}\n"])


@pytest.mark.parametrize("field_index", [2, 3])
def test_negative_number_is_rejected(field_index: int) -> None:
    """Перевіряє заборону від'ємного споживання й тарифу."""
    values = ["Газ", "2026-09-01", "5", "7"]
    values[field_index] = "-0.01"

    with pytest.raises(DataError, match="від'ємним") as caught:
        parse_records([HEADER, ",".join(values) + "\n"])

    assert caught.value.field == ("value", "tariff")[field_index - 2]


def test_zero_is_allowed() -> None:
    """Перевіряє, що нульове споживання і тариф є коректними."""
    assert parse_records([HEADER, "Газ,2026-09-01,0,0.0\n"])[0]["value"] == 0.0


@pytest.mark.parametrize("bad", ["01.09.2026", "2026-9-1", "20260901", "2026-09-01T10:00"])
def test_date_format_is_iso(bad: str) -> None:
    """Перевіряє, що приймається лише формат YYYY-MM-DD."""
    with pytest.raises(DataError, match="YYYY-MM-DD") as caught:
        parse_records([HEADER, f"Газ,{bad},5,7\n"])

    assert caught.value.field == "date"


def test_impossible_date_keeps_cause() -> None:
    """Перевіряє неіснуючу календарну дату та першопричину."""
    with pytest.raises(DataError, match="неіснуюча календарна дата") as caught:
        parse_records([HEADER, "Газ,2026-02-30,5,7\n"])

    assert isinstance(caught.value.__cause__, ValueError)


def test_missing_file_keeps_cause(tmp_path: Path) -> None:
    """Перевіряє, що відсутній файл перетворюється на DataError з OSError."""
    with pytest.raises(DataError, match="не вдалося прочитати файл") as caught:
        load_records(tmp_path / "missing.csv")

    assert isinstance(caught.value.__cause__, FileNotFoundError)


def test_non_utf8_file_is_rejected(tmp_path: Path) -> None:
    """Перевіряє, що файл в іншому кодуванні не читається мовчки."""
    path = tmp_path / "cp1251.csv"
    path.write_bytes((HEADER + "Газ,2026-09-01,5,7\n").encode("cp1251"))

    with pytest.raises(DataError, match="UTF-8") as caught:
        load_records(path)

    assert isinstance(caught.value.__cause__, UnicodeDecodeError)


def test_crlf_file_is_read(write_csv: Callable[..., Path]) -> None:
    """Перевіряє читання CSV із роздільниками рядків Windows."""
    path = write_csv("meter,date,value,tariff\r\nГаз,2026-09-01,5,7\r\n")

    assert load_records(path)[0]["tariff"] == 7.0


def test_input_file_is_not_modified() -> None:
    """Перевіряє, що читання не змінює вхідний файл."""
    path = DATA / "input.csv"
    before = path.read_bytes()

    load_records(path)

    assert path.read_bytes() == before


def test_data_error_without_context() -> None:
    """Перевіряє повідомлення DataError без рядка й поля."""
    assert str(DataError("причина")) == "причина"
