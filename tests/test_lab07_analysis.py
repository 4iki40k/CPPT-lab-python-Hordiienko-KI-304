"""Тести аналізу через протокол лабораторної роботи №7."""

import ast
import inspect
from dataclasses import dataclass
from datetime import date

import pytest

import kzp_lab07.analysis as analysis_module
from kzp_lab07.analysis import (
    DEFAULT_THRESHOLD,
    above_threshold,
    make_summary,
    max_reading,
    total_cost,
    totals_by_meter,
    unique_meters,
)
from kzp_lab07.models import ElectricityReading, MeterTotal, ReadingSummary, WaterReading

READINGS = [
    ElectricityReading("Електроенергія", date(2026, 9, 3), 120.0, 4.0),
    WaterReading("Вода, гаряча", date(2026, 9, 1), 3.0, 100.0),
    ElectricityReading("Електроенергія", date(2026, 9, 1), 50.0, 4.0),
    WaterReading("Вода, гаряча", date(2026, 9, 2), 60.0, 10.0),
]


@dataclass
class FlatReading:
    """Сторонній клас без наслідування від Reading, що відповідає протоколу Billable."""

    meter: str
    date: date
    value: float
    tariff: float

    def cost(self) -> float:
        """Повертає фіксовану вартість для перевірки качиної типізації."""
        return 1000.0


def test_threshold_is_strict_and_sorted() -> None:
    """Перевіряє строгий поріг і порядок за датою та лічильником."""
    selected = above_threshold(READINGS, 50.0)

    assert selected == [READINGS[3], READINGS[0]]


def test_unique_meters() -> None:
    """Перевіряє множину лічильників із повторами."""
    assert unique_meters(READINGS) == {"Електроенергія", "Вода, гаряча"}


def test_totals_by_meter_are_meter_total_values() -> None:
    """Перевіряє витрати за лічильником як незмінні dataclass-значення."""
    assert totals_by_meter(READINGS) == [
        MeterTotal("Вода, гаряча", 63.0, 900.0),
        MeterTotal("Електроенергія", 170.0, 680.0),
    ]


def test_cost_is_polymorphic_for_both_subtypes() -> None:
    """Перевіряє, що analysis використовує формулу кожного підтипу через cost()."""
    readings = [
        ElectricityReading("Е", date(2026, 9, 1), 100, 4, night_share=0.5, night_coefficient=0.5),
        WaterReading("В", date(2026, 9, 1), 10, 30, wastewater_tariff=20),
    ]

    assert total_cost(readings) == pytest.approx(300 + 500)
    assert [item.cost for item in totals_by_meter(readings)] == pytest.approx([500, 300])


def test_duck_typed_object_works_without_inheritance() -> None:
    """Перевіряє, що функції приймають будь-який об'єкт із протоколом Billable."""
    foreign = FlatReading("Тепло", date(2026, 9, 5), 70.0, 1.0)
    mixed = [*READINGS, foreign]

    assert total_cost(mixed) == pytest.approx(1580.0 + 1000.0)
    assert above_threshold(mixed, 65.0) == [READINGS[0], foreign]
    assert make_summary(mixed, "cost", threshold=65.0).metrics == (("cost", 1480.0),)


def test_max_reading_and_tie() -> None:
    """Перевіряє найбільший показник, рівність і порожній вхід."""
    first = WaterReading("А", date(2026, 9, 1), 10, 1)
    second = WaterReading("Б", date(2026, 9, 1), 10, 1)

    assert max_reading(READINGS) is READINGS[0]
    assert max_reading([first, second]) is first
    assert max_reading([]) is None


def test_make_summary_returns_frozen_summary() -> None:
    """Перевіряє ReadingSummary з *metrics, типовим порогом і **labels."""
    summary = make_summary(READINGS, "value", "cost", value="Сума", cost="Вартість")

    assert isinstance(summary, ReadingSummary)
    assert summary.threshold == DEFAULT_THRESHOLD
    assert summary.count == 4
    assert summary.selected == (READINGS[3], READINGS[0])
    assert summary.metrics == (("Сума", 180.0), ("Вартість", 1080.0))
    assert summary.meters == frozenset({"Електроенергія", "Вода, гаряча"})
    assert summary.total_cost == pytest.approx(1580.0)
    assert summary.max_reading is READINGS[0]


def test_metrics_are_zero_when_nothing_selected() -> None:
    """Перевіряє нульові метрики після порожнього відбору."""
    assert make_summary(READINGS, "tariff", threshold=500).metrics == (("tariff", 0.0),)


@pytest.mark.parametrize(
    ("metrics", "labels", "message"),
    [(("amount",), {}, "Невідома метрика: amount"), (("value",), {"cost": "В"}, "Підпис")],
)
def test_wrong_metrics_are_rejected(
    metrics: tuple[str, ...], labels: dict[str, str], message: str
) -> None:
    """Перевіряє невідому метрику і підпис для невибраної метрики."""
    with pytest.raises(ValueError, match=message):
        make_summary(READINGS, *metrics, **labels)


def test_empty_summary() -> None:
    """Перевіряє підсумок для порожнього набору."""
    summary = make_summary([], "value")

    assert summary == ReadingSummary(0, 50.0, (), (("value", 0.0),), frozenset(), (), 0, None)


def test_analysis_has_no_subtype_checks() -> None:
    """Перевіряє, що analysis не викликає isinstance/type і не імпортує конкретних класів."""
    tree = ast.parse(inspect.getsource(analysis_module))
    called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }

    assert not called & {"isinstance", "type", "issubclass"}
    assert not imported & {"ElectricityReading", "WaterReading", "Reading"}
