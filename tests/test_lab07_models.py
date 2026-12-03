"""Тести об'єктної моделі лабораторної роботи №7."""

import dataclasses
import math
from datetime import date

import pytest

from kzp_lab07.models import (
    Billable,
    ElectricityReading,
    InvalidReadingError,
    MeterTotal,
    Reading,
    ReadingSummary,
    WaterReading,
)

DAY = date(2026, 9, 1)


def electricity(value: float = 120.5, tariff: float = 4.32, **extra: float) -> ElectricityReading:
    """Створює тестовий показник електроенергії."""
    return ElectricityReading("Електроенергія", DAY, value, tariff, **extra)


def water(value: float = 3.2, tariff: float = 98.5, **extra: float) -> WaterReading:
    """Створює тестовий показник гарячої води."""
    return WaterReading("Вода, гаряча", DAY, value, tariff, **extra)


# --- Конструктор і властивості ---


def test_constructor_sets_and_normalizes_state() -> None:
    """Перевіряє початковий стан і обрізання пробілів у назві."""
    reading = ElectricityReading("  Електроенергія ", DAY, 5, 4)

    assert (reading.meter, reading.date, reading.value, reading.tariff) == (
        "Електроенергія",
        DAY,
        5.0,
        4.0,
    )
    assert isinstance(reading.value, float)


@pytest.mark.parametrize("value", [0, 0.0, 1e-12, 50.0, 1e9])
def test_value_setter_accepts_zero_and_boundaries(value: float) -> None:
    """Перевіряє коректне, нульове й граничні значення setter-а."""
    reading = electricity()

    reading.value = value

    assert reading.value == value


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (-0.01, "від'ємним"),
        (-1e-12, "від'ємним"),
        (math.nan, "скінченним"),
        (math.inf, "скінченним"),
        ("5", "числом"),
        (True, "числом"),
        (None, "числом"),
    ],
)
@pytest.mark.parametrize("field", ["value", "tariff"])
def test_setter_rejects_invalid_value_without_change(
    field: str, value: object, message: str
) -> None:
    """Перевіряє, що setter відхиляє хибне значення й не змінює стан."""
    reading = electricity()
    before = getattr(reading, field)

    with pytest.raises(InvalidReadingError, match=message) as caught:
        setattr(reading, field, value)

    assert caught.value.field == field
    assert getattr(reading, field) == before


def test_invalid_reading_error_is_value_error() -> None:
    """Перевіряє, що помилка інваріанта сумісна з ValueError."""
    assert issubclass(InvalidReadingError, ValueError)


@pytest.mark.parametrize("meter", ["", "   ", None])
def test_empty_meter_is_rejected(meter: object) -> None:
    """Перевіряє, що назва лічильника обов'язкова."""
    with pytest.raises(InvalidReadingError) as caught:
        WaterReading(meter, DAY, 1, 1)  # type: ignore[arg-type]

    assert caught.value.field == "meter"


def test_date_must_be_date() -> None:
    """Перевіряє, що дата має бути datetime.date, а не рядком."""
    with pytest.raises(InvalidReadingError) as caught:
        WaterReading("Вода", "2026-09-01", 1, 1)  # type: ignore[arg-type]

    assert caught.value.field == "date"


def test_constructor_validates_through_setter() -> None:
    """Перевіряє, що конструктор використовує ту саму перевірку, що й setter."""
    with pytest.raises(InvalidReadingError, match="від'ємним"):
        electricity(value=-1)


@pytest.mark.parametrize("field", ["meter", "date"])
def test_identity_fields_are_read_only(field: str) -> None:
    """Перевіряє, що meter і date не мають setter-а."""
    reading = electricity()

    with pytest.raises(AttributeError):
        setattr(reading, field, "інше")


# --- Підтипи та поліморфний cost() ---


def test_base_reading_does_not_define_cost() -> None:
    """Перевіряє, що базовий клас лише оголошує операцію cost()."""
    with pytest.raises(NotImplementedError):
        Reading("Газ", DAY, 1, 1).cost()


def test_default_costs_equal_value_times_tariff() -> None:
    """Перевіряє, що з типовими параметрами обидва підтипи дають value × tariff (як ЛР6)."""
    assert electricity().cost() == pytest.approx(120.5 * 4.32)
    assert water().cost() == pytest.approx(3.2 * 98.5)


def test_electricity_cost_with_night_share() -> None:
    """Перевіряє формулу електроенергії з нічною часткою."""
    reading = electricity(value=100, tariff=4, night_share=0.25, night_coefficient=0.5)

    assert reading.cost() == pytest.approx(300 + 50)


def test_water_cost_with_wastewater() -> None:
    """Перевіряє формулу води з тарифом водовідведення."""
    assert water(value=10, tariff=30, wastewater_tariff=20).cost() == pytest.approx(500)


def test_subtypes_have_different_formulas() -> None:
    """Перевіряє, що за однакових спільних полів підтипи рахують по-різному."""
    night = ElectricityReading("Лічильник", DAY, 100, 4, night_share=0.5)
    sewer = WaterReading("Лічильник", DAY, 100, 4, wastewater_tariff=1)

    assert night.cost() < 400 < sewer.cost()


@pytest.mark.parametrize("field", ["night_share", "night_coefficient"])
@pytest.mark.parametrize("bad", [-0.1, 1.01, math.nan])
def test_electricity_fractions_are_validated(field: str, bad: float) -> None:
    """Перевіряє межі 0..1 нічних параметрів."""
    with pytest.raises(InvalidReadingError) as caught:
        electricity(**{field: bad})

    assert caught.value.field == field


@pytest.mark.parametrize("value", [0.0, 1.0])
def test_electricity_fraction_boundaries(value: float) -> None:
    """Перевіряє, що 0 і 1 — допустимі межі частки й коефіцієнта."""
    reading = electricity(night_share=value, night_coefficient=value)

    assert (reading.night_share, reading.night_coefficient) == (value, value)


def test_wastewater_tariff_is_validated() -> None:
    """Перевіряє setter тарифу водовідведення."""
    reading = water()

    with pytest.raises(InvalidReadingError):
        reading.wastewater_tariff = -1

    assert reading.wastewater_tariff == 0.0


def test_setter_change_is_reflected_in_cost() -> None:
    """Перевіряє, що зміна value через setter змінює вартість."""
    reading = water(value=1, tariff=10)

    reading.value = 2

    assert reading.cost() == 20


# --- Спеціальні методи ---


def test_str_is_for_reader() -> None:
    """Перевіряє коротке подання у форматі звіту."""
    assert str(electricity()) == "Електроенергія (2026-09-01): 120.50"


def test_repr_is_diagnostic_and_recreates_object() -> None:
    """Перевіряє, що repr містить тип і всі параметри та відтворює рівний об'єкт."""
    reading = water(wastewater_tariff=12.5)

    text = repr(reading)

    assert text == (
        "WaterReading(meter='Вода, гаряча', reading_date=datetime.date(2026, 9, 1), "
        "value=3.2, tariff=98.5, wastewater_tariff=12.5)"
    )
    namespace = {"WaterReading": WaterReading, "datetime": __import__("datetime")}
    assert eval(text, namespace) == reading


def test_equal_state_means_equal_objects() -> None:
    """Перевіряє рівність дубльованих показників і нерівність за будь-яким полем."""
    assert electricity() == electricity()
    assert electricity() != electricity(value=121)
    assert electricity() != electricity(night_share=0.1)
    assert water() != water(wastewater_tariff=1)


def test_different_subtypes_are_not_equal() -> None:
    """Перевіряє, що підтипи з однаковими спільними полями не рівні."""
    assert ElectricityReading("Л", DAY, 1, 1) != WaterReading("Л", DAY, 1, 1)


def test_equality_with_foreign_type() -> None:
    """Перевіряє NotImplemented для несумісного типу."""
    reading = electricity()

    assert reading.__eq__("рядок") is NotImplemented
    assert reading != "Електроенергія (2026-09-01): 120.50"


def test_duplicates_are_counted_by_equality() -> None:
    """Перевіряє пошук дублікатів через __eq__ у списку."""
    readings = [electricity(), water(), electricity()]

    assert readings.count(electricity()) == 2


def test_readings_are_unhashable() -> None:
    """Перевіряє, що змінювані об'єкти не можна покласти в множину."""
    with pytest.raises(TypeError):
        {electricity()}  # noqa: B018


def test_ordering_by_date_then_meter() -> None:
    """Перевіряє __lt__ і стабільне сортування за датою та лічильником."""
    late = ElectricityReading("Електроенергія", date(2026, 10, 1), 1, 1)
    water_first = WaterReading("Вода", DAY, 1, 1)
    electricity_first = ElectricityReading("Електроенергія", DAY, 1, 1)

    assert sorted([late, electricity_first, water_first]) == [
        water_first,
        electricity_first,
        late,
    ]
    assert water_first < late
    assert electricity_first.__lt__(5) is NotImplemented


# --- Dataclass і протокол ---


def test_meter_total_is_frozen_and_comparable() -> None:
    """Перевіряє незмінність, рівність і впорядкування MeterTotal."""
    total = MeterTotal("Вода", 3.0, 300.0)

    with pytest.raises(dataclasses.FrozenInstanceError):
        total.cost = 0.0  # type: ignore[misc]

    assert total == MeterTotal("Вода", 3.0, 300.0)
    assert sorted([MeterTotal("Б", 1, 1), total]) == [MeterTotal("Б", 1, 1), total]
    assert hash(total) == hash(MeterTotal("Вода", 3.0, 300.0))


def test_reading_summary_is_frozen() -> None:
    """Перевіряє незмінність ReadingSummary."""
    summary = ReadingSummary(0, 50.0, (), (), frozenset(), (), 0.0, None)

    with pytest.raises(dataclasses.FrozenInstanceError):
        summary.count = 1  # type: ignore[misc]

    assert summary == ReadingSummary(0, 50.0, (), (), frozenset(), (), 0.0, None)


def test_subtypes_satisfy_protocol() -> None:
    """Перевіряє, що обидва підтипи відповідають протоколу Billable."""
    assert isinstance(electricity(), Billable)
    assert isinstance(water(), Billable)
    assert not isinstance("рядок", Billable)
