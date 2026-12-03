"""Обчислення над показниками через протокол Billable без перевірки конкретних класів."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence

from .models import Billable, MeterTotal, ReadingSummary

DEFAULT_THRESHOLD = 50.0

# Метрики для make_summary: кожна викликає лише властивість або метод протоколу.
METRICS: dict[str, Callable[[Billable], float]] = {
    "value": lambda reading: reading.value,
    "tariff": lambda reading: reading.tariff,
    "cost": lambda reading: reading.cost(),
}


def above_threshold(readings: Iterable[Billable], threshold: float) -> list[Billable]:
    """Відбирає показники зі споживанням строго понад поріг, за датою й лічильником."""
    selected = [reading for reading in readings if reading.value > threshold]
    return sorted(selected, key=lambda reading: (reading.date, reading.meter))


def unique_meters(readings: Iterable[Billable]) -> set[str]:
    """Повертає множину унікальних назв лічильників."""
    return {reading.meter for reading in readings}


def totals_by_meter(readings: Sequence[Billable]) -> list[MeterTotal]:
    """Обчислює споживання й витрати за кожним лічильником, впорядковано за назвою."""
    return [
        MeterTotal(
            meter=meter,
            consumption=sum(r.value for r in readings if r.meter == meter),
            # cost() поліморфний: формулу визначає підтип, а не ця функція.
            cost=sum(r.cost() for r in readings if r.meter == meter),
        )
        for meter in sorted(unique_meters(readings))
    ]


def total_cost(readings: Iterable[Billable]) -> float:
    """Обчислює загальну вартість споживання."""
    return sum(reading.cost() for reading in readings)


def max_reading(readings: Iterable[Billable]) -> Billable | None:
    """Повертає показник із найбільшим споживанням; за рівності — перший."""
    return max(readings, key=lambda reading: reading.value, default=None)


def make_summary(
    readings: Sequence[Billable],
    *metrics: str,
    threshold: float = DEFAULT_THRESHOLD,
    **labels: str,
) -> ReadingSummary:
    """Формує незмінний підсумок і довільні метрики для показників понад поріг.

    ``metrics`` — назви з METRICS, ``labels`` — їхні підписи. Невідома метрика
    або підпис для невибраної метрики дають ValueError.
    """
    unknown = [name for name in metrics if name not in METRICS]
    if unknown:
        raise ValueError(f"Невідома метрика: {', '.join(unknown)}")
    orphan_labels = [name for name in labels if name not in metrics]
    if orphan_labels:
        raise ValueError(f"Підпис для невибраної метрики: {', '.join(orphan_labels)}")

    selected = above_threshold(readings, threshold)
    return ReadingSummary(
        count=len(readings),
        threshold=threshold,
        selected=tuple(selected),
        metrics=tuple(
            (labels.get(name, name), float(sum(METRICS[name](reading) for reading in selected)))
            for name in metrics
        ),
        meters=frozenset(unique_meters(readings)),
        by_meter=tuple(totals_by_meter(readings)),
        total_cost=total_cost(readings),
        max_reading=max_reading(readings),
    )
