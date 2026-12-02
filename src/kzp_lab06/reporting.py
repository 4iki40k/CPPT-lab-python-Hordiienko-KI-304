"""Форматування й запис текстового звіту лабораторної роботи №6."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import cast

from .loader import ReadingRecord

TITLE = "Комунальні показники — варіант 9"
NO_DATA = "немає даних"


def format_reading(record: ReadingRecord) -> str:
    """Форматує запис як «лічильник (дата): значення»."""
    return f"{record['meter']} ({record['date'].isoformat()}): {record['value']:.2f}"


def _format_totals(title: str, totals: Mapping[str, float]) -> list[str]:
    """Форматує словник сум рядками з відступом у порядку назв лічильників."""
    if not totals:
        return [f"{title}: {NO_DATA}"]
    return [f"{title}:"] + [f"  {meter}: {totals[meter]:.2f}" for meter in sorted(totals)]


def format_report(summary: Mapping[str, object]) -> str:
    """Форматує підсумок make_summary у детермінований текстовий звіт."""
    selected = cast(list[ReadingRecord], summary["selected"])
    metrics = cast(dict[str, float], summary["metrics"])
    meters = cast(set[str], summary["meters"])
    best = cast(ReadingRecord | None, summary["max_reading"])

    lines = [
        TITLE,
        f"Записів: {summary['count']}",
        f"Поріг споживання: {cast(float, summary['threshold']):.2f}",
        f"Понад поріг: {len(selected)}",
    ]
    lines += [f"  {format_reading(record)}" for record in selected]
    lines += [f"{label}: {amount:.2f}" for label, amount in metrics.items()]
    lines.append(f"Лічильники ({len(meters)}): {'; '.join(sorted(meters)) or NO_DATA}")
    lines += _format_totals(
        "Споживання за лічильниками", cast(dict[str, float], summary["consumption_by_meter"])
    )
    lines += _format_totals(
        "Вартість за лічильниками", cast(dict[str, float], summary["cost_by_meter"])
    )
    lines.append(f"Загальна вартість споживання: {cast(float, summary['total_cost']):.2f}")
    lines.append(f"Найбільший показник: {format_reading(best) if best else NO_DATA}")
    return "\n".join(lines) + "\n"


def write_report(path: Path, text: str) -> None:
    """Створює батьківські каталоги й записує звіт у файл UTF-8 з LF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # with гарантує закриття файла навіть у разі помилки запису.
    with path.open("w", encoding="utf-8", newline="\n") as target:
        target.write(text)
