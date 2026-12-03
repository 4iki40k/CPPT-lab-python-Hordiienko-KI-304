"""Форматування й безпечний запис текстового звіту лабораторної роботи №7.

Формат звіту збігається з лабораторною №6.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import TracebackType
from typing import TextIO

from .models import MeterTotal, ReadingSummary

TITLE = "Комунальні показники — варіант 9"
NO_DATA = "немає даних"


def _format_totals(title: str, totals: list[tuple[str, float]]) -> list[str]:
    """Форматує пари «лічильник — сума» рядками з відступом."""
    if not totals:
        return [f"{title}: {NO_DATA}"]
    return [f"{title}:"] + [f"  {meter}: {amount:.2f}" for meter, amount in totals]


def format_report(summary: ReadingSummary) -> str:
    """Форматує ReadingSummary у детермінований текстовий звіт."""
    by_meter: tuple[MeterTotal, ...] = tuple(sorted(summary.by_meter))
    lines = [
        TITLE,
        f"Записів: {summary.count}",
        f"Поріг споживання: {summary.threshold:.2f}",
        f"Понад поріг: {len(summary.selected)}",
    ]
    # str(reading) визначено в моделі: «лічильник (дата): значення».
    lines += [f"  {reading}" for reading in summary.selected]
    lines += [f"{label}: {amount:.2f}" for label, amount in summary.metrics]
    lines.append(
        f"Лічильники ({len(summary.meters)}): {'; '.join(sorted(summary.meters)) or NO_DATA}"
    )
    lines += _format_totals(
        "Споживання за лічильниками", [(item.meter, item.consumption) for item in by_meter]
    )
    lines += _format_totals(
        "Вартість за лічильниками", [(item.meter, item.cost) for item in by_meter]
    )
    lines.append(f"Загальна вартість споживання: {summary.total_cost:.2f}")
    best = summary.max_reading
    lines.append(f"Найбільший показник: {best if best is not None else NO_DATA}")
    return "\n".join(lines) + "\n"


class SafeReportWriter:
    """Контекстний менеджер безпечного запису звіту.

    Текст пишеться в тимчасовий файл поруч із цільовим. Після успішного блоку
    тимчасовий файл атомарно замінює цільовий (os.replace). Якщо в блоці виник
    виняток, тимчасовий файл закривається й видаляється, а наявний звіт не змінюється.
    Виняток не пригнічується.
    """

    def __init__(self, path: Path) -> None:
        """Запам'ятовує шлях цільового звіту."""
        self.path = path
        self.temporary = path.with_name(f".{path.name}.tmp")
        self._file: TextIO | None = None

    def __enter__(self) -> TextIO:
        """Створює каталог і відкриває тимчасовий файл UTF-8 з LF."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.temporary.open("w", encoding="utf-8", newline="\n")
        return self._file

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Закриває файл і публікує або відкидає результат."""
        if self._file is None:
            return
        self._file.close()
        if exc_type is not None:
            self.temporary.unlink(missing_ok=True)
            return
        try:
            os.replace(self.temporary, self.path)
        except OSError:
            # Якщо цільовий шлях недоступний, тимчасовий файл не залишається.
            self.temporary.unlink(missing_ok=True)
            raise


def write_report(path: Path, text: str) -> None:
    """Записує звіт через SafeReportWriter."""
    with SafeReportWriter(path) as target:
        target.write(text)
