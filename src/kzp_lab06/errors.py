"""Помилки вхідних даних лабораторної роботи №6."""

from __future__ import annotations


class DataError(ValueError):
    """Помилка формату або значення вхідних даних.

    Атрибути ``row`` і ``field`` вказують фізичний рядок CSV і назву поля,
    якщо їх можна визначити; ``reason`` містить опис без контексту.
    """

    def __init__(self, reason: str, *, row: int | None = None, field: str | None = None) -> None:
        """Створює помилку з причиною, номером рядка та назвою поля."""
        self.reason = reason
        self.row = row
        self.field = field
        super().__init__(self._describe())

    def _describe(self) -> str:
        """Формує повідомлення з контекстом рядка й поля."""
        context = []
        if self.row is not None:
            context.append(f"Рядок {self.row}")
        if self.field is not None:
            context.append(f"поле {self.field}")
        if not context:
            return self.reason
        return f"{', '.join(context)}: {self.reason}"
