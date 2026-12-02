"""Тести функцій аналізу лабораторної роботи №6."""

import copy
from datetime import date

import pytest

from kzp_lab06.analysis import (
    DEFAULT_THRESHOLD,
    above_threshold,
    make_summary,
    max_reading,
    reading_cost,
    total_cost,
    totals_by_meter,
    unique_meters,
)
from kzp_lab06.loader import ReadingRecord


def reading(meter: str, day: int, value: float, tariff: float = 2.0) -> ReadingRecord:
    """Створює тестовий запис за вересень 2026 року."""
    return {"meter": meter, "date": date(2026, 9, day), "value": value, "tariff": tariff}


RECORDS = [
    reading("Електроенергія", 3, 120.0, 4.0),
    reading("Вода, гаряча", 1, 3.0, 100.0),
    reading("Електроенергія", 1, 50.0, 4.0),
    reading("Вода, гаряча", 2, 60.0, 10.0),
]


def test_reading_cost() -> None:
    """Перевіряє вартість запису як value × tariff."""
    assert reading_cost(reading("Газ", 1, 25.0, 7.96)) == pytest.approx(199.0)


def test_threshold_is_strict_and_result_is_sorted() -> None:
    """Перевіряє строгий поріг (50 не входить) і порядок за датою та лічильником."""
    selected = above_threshold(RECORDS, 50.0)

    assert [(record["date"].day, record["value"]) for record in selected] == [(2, 60.0), (3, 120.0)]


def test_threshold_can_select_nothing() -> None:
    """Перевіряє порожній результат відбору."""
    assert above_threshold(RECORDS, 1000.0) == []


def test_unique_meters_removes_duplicates() -> None:
    """Перевіряє множину лічильників із повторами."""
    assert unique_meters(RECORDS) == {"Електроенергія", "Вода, гаряча"}


def test_totals_by_meter_are_sorted_and_summed() -> None:
    """Перевіряє суми споживання та вартості за лічильником і порядок ключів."""
    consumption = totals_by_meter(RECORDS)
    cost = totals_by_meter(RECORDS, reading_cost)

    assert list(consumption) == ["Вода, гаряча", "Електроенергія"]
    assert consumption == {"Вода, гаряча": 63.0, "Електроенергія": 170.0}
    assert cost == {"Вода, гаряча": 900.0, "Електроенергія": 680.0}


def test_duplicate_records_are_counted_twice() -> None:
    """Перевіряє правило: повний дублікат рядка входить у суми двічі."""
    duplicate = reading("Газ", 1, 5.0, 7.0)

    assert totals_by_meter([duplicate, duplicate]) == {"Газ": 10.0}
    assert unique_meters([duplicate, duplicate]) == {"Газ"}


def test_total_cost_and_empty_input() -> None:
    """Перевіряє загальну вартість і нуль для порожнього входу."""
    assert total_cost(RECORDS) == pytest.approx(1580.0)
    assert total_cost([]) == 0


def test_max_reading_and_tie() -> None:
    """Перевіряє найбільший показник і вибір першого запису за рівності."""
    first = reading("А", 1, 10.0)
    second = reading("Б", 2, 10.0)

    assert max_reading(RECORDS) == RECORDS[0]
    assert max_reading([first, second]) is first
    assert max_reading([]) is None


def test_make_summary_uses_args_default_and_kwargs() -> None:
    """Перевіряє *metrics, типовий поріг і підписи через **labels."""
    summary = make_summary(RECORDS, "value", "cost", value="Сума", cost="Вартість")

    assert summary["threshold"] == DEFAULT_THRESHOLD == 50.0
    assert summary["count"] == 4
    assert summary["metrics"] == {"Сума": 180.0, "Вартість": 1080.0}
    assert summary["meters"] == {"Електроенергія", "Вода, гаряча"}
    assert summary["max_reading"] == RECORDS[0]


def test_make_summary_without_labels_uses_metric_names() -> None:
    """Перевіряє назву метрики як підпис за замовчуванням і явний поріг."""
    summary = make_summary(RECORDS, "tariff", threshold=0.0)

    assert summary["metrics"] == {"tariff": 118.0}
    assert len(summary["selected"]) == 4


def test_make_summary_without_metrics() -> None:
    """Перевіряє виклик без довільних аргументів."""
    assert make_summary(RECORDS)["metrics"] == {}


def test_metrics_are_zero_when_nothing_selected() -> None:
    """Перевіряє, що вибрані метрики дорівнюють 0.0 після порожнього відбору."""
    summary = make_summary(RECORDS, "value", threshold=500.0)

    assert summary["metrics"] == {"value": 0.0}
    assert summary["selected"] == []


def test_unknown_metric_is_rejected() -> None:
    """Перевіряє явну помилку для невідомої назви метрики."""
    with pytest.raises(ValueError, match="Невідома метрика: amount"):
        make_summary(RECORDS, "value", "amount")


def test_label_for_missing_metric_is_rejected() -> None:
    """Перевіряє, що підпис без відповідної метрики не ігнорується мовчки."""
    with pytest.raises(ValueError, match="Підпис для невибраної метрики: cost"):
        make_summary(RECORDS, "value", cost="Вартість")


def test_empty_summary() -> None:
    """Перевіряє підсумок для порожнього набору записів."""
    summary = make_summary([], "value")

    assert summary["count"] == 0
    assert summary["meters"] == set()
    assert summary["consumption_by_meter"] == {}
    assert summary["total_cost"] == 0
    assert summary["max_reading"] is None
    assert summary["metrics"] == {"value": 0.0}


def test_analysis_does_not_modify_input() -> None:
    """Перевіряє, що обчислення не змінюють вхідний список."""
    before = copy.deepcopy(RECORDS)

    make_summary(RECORDS, "value", "cost")

    assert before == RECORDS
