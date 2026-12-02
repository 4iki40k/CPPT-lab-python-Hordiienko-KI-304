"""Читання CSV комунальних показників і перетворення рядків на типізовані записи."""

from __future__ import annotations

import csv
import math
import re
from collections.abc import Iterable
from datetime import date
from pathlib import Path
from typing import TypedDict

from .errors import DataError

REQUIRED_FIELDS = ("meter", "date", "value", "tariff")
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class ReadingRecord(TypedDict):
    """Типізований запис одного показника лічильника."""

    meter: str
    date: date
    value: float
    tariff: float


def load_records(path: Path) -> list[ReadingRecord]:
    """Читає CSV-файл UTF-8 і повертає перевірені записи.

    Файл лише із заголовком дає порожній список. Повністю порожній файл,
    неправильний заголовок або хибне значення спричиняють DataError.
    """
    try:
        with path.open("r", encoding="utf-8", newline="") as source:
            return parse_records(source)
    except UnicodeDecodeError as error:
        raise DataError(f"файл не є коректним UTF-8: {path}") from error
    except OSError as error:
        raise DataError(f"не вдалося прочитати файл: {path}") from error


def parse_records(lines: Iterable[str]) -> list[ReadingRecord]:
    """Розбирає CSV-рядки з заголовком через csv.DictReader."""
    reader = csv.DictReader(lines)
    check_header(reader.fieldnames)
    # line_num — фізичний рядок, на якому завершився запис; порожні рядки DictReader пропускає.
    return [parse_record(row, reader.line_num) for row in reader]


def check_header(fieldnames: Iterable[str] | None) -> None:
    """Перевіряє, що заголовок містить рівно поля meter, date, value, tariff."""
    if fieldnames is None:
        raise DataError("CSV порожній: відсутній заголовок", row=1)
    names = [name.strip() for name in fieldnames]
    duplicated = sorted({name for name in names if names.count(name) > 1})
    if duplicated:
        raise DataError(f"повторені стовпці: {', '.join(duplicated)}", row=1)
    missing = [name for name in REQUIRED_FIELDS if name not in names]
    if missing:
        raise DataError(f"відсутні стовпці: {', '.join(missing)}", row=1)
    extra = [name for name in names if name not in REQUIRED_FIELDS]
    if extra:
        raise DataError(f"зайві стовпці: {', '.join(extra)}", row=1)


def parse_record(row: dict[str | None, str | None], row_number: int) -> ReadingRecord:
    """Перетворює один рядок DictReader на запис зі встановленими типами."""
    if None in row:
        raise DataError("зайві значення поза заголовком", row=row_number)
    stripped = {(key or "").strip(): value for key, value in row.items()}
    return {
        "meter": parse_text(stripped, "meter", row_number),
        "date": parse_date(stripped, "date", row_number),
        "value": parse_amount(stripped, "value", row_number),
        "tariff": parse_amount(stripped, "tariff", row_number),
    }


def _raw_value(row: dict[str, str | None], field: str, row_number: int) -> str:
    """Повертає текст поля без крайових пробілів або повідомляє про відсутнє значення."""
    raw = row.get(field)
    if raw is None:
        raise DataError("відсутнє значення в рядку", row=row_number, field=field)
    text = raw.strip()
    if not text:
        raise DataError("значення порожнє", row=row_number, field=field)
    return text


def parse_text(row: dict[str, str | None], field: str, row_number: int) -> str:
    """Нормалізує непорожнє текстове поле."""
    return _raw_value(row, field, row_number)


def parse_date(row: dict[str, str | None], field: str, row_number: int) -> date:
    """Перетворює поле на календарну дату ISO YYYY-MM-DD."""
    text = _raw_value(row, field, row_number)
    if not _ISO_DATE.fullmatch(text):
        raise DataError(
            f"очікується дата у форматі YYYY-MM-DD, отримано {text!r}",
            row=row_number,
            field=field,
        )
    try:
        return date.fromisoformat(text)
    except ValueError as error:
        raise DataError(
            f"неіснуюча календарна дата {text!r}", row=row_number, field=field
        ) from error


def parse_amount(row: dict[str, str | None], field: str, row_number: int) -> float:
    """Перетворює поле на скінченне невід'ємне число з крапкою."""
    text = _raw_value(row, field, row_number)
    try:
        amount = float(text)
    except ValueError as error:
        raise DataError(
            f"має бути числом, отримано {text!r}", row=row_number, field=field
        ) from error
    if not math.isfinite(amount):
        raise DataError(
            f"має бути скінченним числом, отримано {text!r}", row=row_number, field=field
        )
    if amount < 0:
        raise DataError("не може бути від'ємним", row=row_number, field=field)
    return amount
