"""Читання CSV комунальних показників і перетворення рядків на об'єкти моделі."""

from __future__ import annotations

import csv
import math
import re
from collections.abc import Iterable
from datetime import date
from pathlib import Path

from .errors import DataError
from .models import ElectricityReading, InvalidReadingError, Reading, WaterReading

REQUIRED_FIELDS = ("meter", "date", "value", "tariff")
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")

# Префікс назви лічильника (без регістру) → підтип. Лише тут код знає про конкретні класи.
READING_TYPES: tuple[tuple[str, type[Reading]], ...] = (
    ("електр", ElectricityReading),
    ("вода", WaterReading),
)


def load_readings(path: Path) -> list[Reading]:
    """Читає CSV-файл UTF-8 і повертає перевірені об'єкти показників.

    Файл лише із заголовком дає порожній список. Повністю порожній файл,
    неправильний заголовок, хибне значення або невідомий лічильник спричиняють DataError.
    """
    try:
        with path.open("r", encoding="utf-8", newline="") as source:
            return parse_readings(source)
    except UnicodeDecodeError as error:
        raise DataError(f"файл не є коректним UTF-8: {path}") from error
    except OSError as error:
        raise DataError(f"не вдалося прочитати файл: {path}") from error


def parse_readings(lines: Iterable[str]) -> list[Reading]:
    """Розбирає CSV-рядки з заголовком через csv.DictReader у список об'єктів."""
    reader = csv.DictReader(lines)
    check_header(reader.fieldnames)
    return [parse_row(row, reader.line_num) for row in reader]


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


def reading_type(meter: str) -> type[Reading]:
    """Вибирає підтип показника за назвою лічильника без урахування регістру."""
    key = meter.strip().casefold()
    for prefix, kind in READING_TYPES:
        if key.startswith(prefix):
            return kind
    raise ValueError(f"невідомий тип лічильника {meter!r}")


def build_reading(meter: str, reading_date: date, value: float, tariff: float) -> Reading:
    """Створює об'єкт відповідного підтипу; модель перевіряє власні інваріанти."""
    return reading_type(meter)(meter, reading_date, value, tariff)


def parse_row(row: dict[str | None, str | None], row_number: int) -> Reading:
    """Перетворює один рядок DictReader на об'єкт показника."""
    if None in row:
        raise DataError("зайві значення поза заголовком", row=row_number)
    fields = {(key or "").strip(): value for key, value in row.items()}
    meter = _raw_value(fields, "meter", row_number)
    reading_date = _parse_date(fields, row_number)
    value = _parse_number(fields, "value", row_number)
    tariff = _parse_number(fields, "tariff", row_number)
    try:
        return build_reading(meter, reading_date, value, tariff)
    except InvalidReadingError as error:
        raise DataError(error.reason, row=row_number, field=error.field) from error
    except ValueError as error:
        # InvalidReadingError теж є ValueError, тому перехоплюється першим.
        raise DataError(str(error), row=row_number, field="meter") from error


def _raw_value(fields: dict[str, str | None], field: str, row_number: int) -> str:
    """Повертає текст поля без крайових пробілів або повідомляє про відсутнє значення."""
    raw = fields.get(field)
    if raw is None:
        raise DataError("відсутнє значення в рядку", row=row_number, field=field)
    text = raw.strip()
    if not text:
        raise DataError("значення порожнє", row=row_number, field=field)
    return text


def _parse_date(fields: dict[str, str | None], row_number: int) -> date:
    """Перетворює поле date на календарну дату ISO YYYY-MM-DD."""
    text = _raw_value(fields, "date", row_number)
    if not _ISO_DATE.fullmatch(text):
        raise DataError(
            f"очікується дата у форматі YYYY-MM-DD, отримано {text!r}",
            row=row_number,
            field="date",
        )
    try:
        return date.fromisoformat(text)
    except ValueError as error:
        raise DataError(
            f"неіснуюча календарна дата {text!r}", row=row_number, field="date"
        ) from error


def _parse_number(fields: dict[str, str | None], field: str, row_number: int) -> float:
    """Перетворює текст на float; допустимість значення перевіряє модель."""
    text = _raw_value(fields, field, row_number)
    try:
        number = float(text)
    except ValueError as error:
        raise DataError(
            f"має бути числом, отримано {text!r}", row=row_number, field=field
        ) from error
    if not math.isfinite(number):
        # Текст зберігається в повідомленні, як у ЛР6, щоб помилки CLI збігалися.
        raise DataError(
            f"має бути скінченним числом, отримано {text!r}", row=row_number, field=field
        )
    return number
