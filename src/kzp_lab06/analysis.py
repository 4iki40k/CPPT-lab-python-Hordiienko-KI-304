"""Обчислення над записами комунальних показників без доступу до файлів."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence

from .loader import ReadingRecord

DEFAULT_THRESHOLD = 50.0


def reading_cost(record: ReadingRecord) -> float:
    """Повертає вартість споживання одного запису: value × tariff."""
    return record["value"] * record["tariff"]


# Метрики, які можна підсумувати у make_summary; cost обчислюється, а не читається з CSV.
METRICS: dict[str, Callable[[ReadingRecord], float]] = {
    "value": lambda record: record["value"],
    "tariff": lambda record: record["tariff"],
    "cost": reading_cost,
}


def above_threshold(records: Iterable[ReadingRecord], threshold: float) -> list[ReadingRecord]:
    """Відбирає записи зі споживанням строго понад поріг, впорядковані за датою й лічильником."""
    selected = [record for record in records if record["value"] > threshold]
    return sorted(selected, key=lambda record: (record["date"], record["meter"]))


def unique_meters(records: Iterable[ReadingRecord]) -> set[str]:
    """Повертає множину унікальних назв лічильників."""
    return {record["meter"] for record in records}


def totals_by_meter(
    records: Sequence[ReadingRecord],
    metric: Callable[[ReadingRecord], float] = METRICS["value"],
) -> dict[str, float]:
    """Підсумовує метрику за лічильниками; ключі впорядковано за назвою."""
    return {
        meter: sum(metric(record) for record in records if record["meter"] == meter)
        for meter in sorted(unique_meters(records))
    }


def total_cost(records: Iterable[ReadingRecord]) -> float:
    """Обчислює загальну вартість споживання."""
    return sum(reading_cost(record) for record in records)


def max_reading(records: Iterable[ReadingRecord]) -> ReadingRecord | None:
    """Повертає запис із найбільшим показником; за рівності — перший у вхідному порядку."""
    return max(records, key=lambda record: record["value"], default=None)


def make_summary(
    records: Sequence[ReadingRecord],
    *metrics: str,
    threshold: float = DEFAULT_THRESHOLD,
    **labels: str,
) -> dict[str, object]:
    """Формує підсумок звіту та довільні метрики для записів понад поріг.

    ``metrics`` — назви метрик із METRICS, які підсумовуються для відібраних записів;
    ``labels`` задають підписи цих метрик у результаті. Невідома назва метрики
    або підпис для метрики, якої немає серед ``metrics``, дають ValueError.
    """
    unknown = [name for name in metrics if name not in METRICS]
    if unknown:
        raise ValueError(f"Невідома метрика: {', '.join(unknown)}")
    orphan_labels = [name for name in labels if name not in metrics]
    if orphan_labels:
        raise ValueError(f"Підпис для невибраної метрики: {', '.join(orphan_labels)}")

    selected = above_threshold(records, threshold)
    return {
        "count": len(records),
        "threshold": threshold,
        "selected": selected,
        # Якщо після відбору записів немає, вибрані метрики дорівнюють 0.0.
        "metrics": {
            labels.get(name, name): float(sum(METRICS[name](record) for record in selected))
            for name in metrics
        },
        "meters": unique_meters(records),
        "consumption_by_meter": totals_by_meter(records),
        "cost_by_meter": totals_by_meter(records, reading_cost),
        "total_cost": total_cost(records),
        "max_reading": max_reading(records),
    }
