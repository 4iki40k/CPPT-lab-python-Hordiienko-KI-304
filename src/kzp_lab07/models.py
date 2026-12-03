"""Об'єктна модель комунальних показників: базовий клас, підтипи, протокол і dataclass."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Protocol, runtime_checkable


class InvalidReadingError(ValueError):
    """Порушення інваріанта показника з назвою поля, яке його спричинило."""

    def __init__(self, field: str, reason: str) -> None:
        """Створює помилку для поля ``field`` з поясненням ``reason``."""
        self.field = field
        self.reason = reason
        super().__init__(f"{field}: {reason}")


def _checked_amount(field: str, value: float) -> float:
    """Перевіряє, що число скінченне й невід'ємне, і повертає його як float."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise InvalidReadingError(field, f"має бути числом, отримано {value!r}")
    if not math.isfinite(value):
        raise InvalidReadingError(field, f"має бути скінченним числом, отримано {value!r}")
    if value < 0:
        raise InvalidReadingError(field, "не може бути від'ємним")
    return float(value)


def _checked_fraction(field: str, value: float) -> float:
    """Перевіряє, що число лежить у межах від 0 до 1 включно."""
    amount = _checked_amount(field, value)
    if amount > 1:
        raise InvalidReadingError(field, "має бути в межах від 0 до 1")
    return amount


@runtime_checkable
class Billable(Protocol):
    """Протокол показника, для якого можна обчислити вартість.

    Analysis залежить лише від цих властивостей і методу, а не від конкретного класу.
    """

    @property
    def meter(self) -> str:
        """Назва лічильника."""
        ...

    @property
    def date(self) -> date:
        """Дата показника."""
        ...

    @property
    def value(self) -> float:
        """Обсяг споживання."""
        ...

    @property
    def tariff(self) -> float:
        """Тариф за одиницю."""
        ...

    def cost(self) -> float:
        """Повертає вартість споживання."""
        ...


class Reading:
    """Базовий показник лічильника зі спільним станом і контрактом cost().

    Інваріанти: meter — непорожній рядок без крайових пробілів; date — datetime.date;
    value і tariff — скінченні невід'ємні числа. meter і date задаються лише
    в конструкторі, value і tariff можна змінювати через setter із перевіркою.
    """

    def __init__(self, meter: str, reading_date: date, value: float, tariff: float) -> None:
        """Створює показник і перевіряє всі поля."""
        if not isinstance(meter, str) or not meter.strip():
            raise InvalidReadingError("meter", "назва лічильника не може бути порожньою")
        if not isinstance(reading_date, date):
            raise InvalidReadingError(
                "date", f"очікується datetime.date, отримано {reading_date!r}"
            )
        self._meter = meter.strip()
        self._date = reading_date
        self.value = value
        self.tariff = tariff

    @property
    def meter(self) -> str:
        """Повертає назву лічильника."""
        return self._meter

    @property
    def date(self) -> date:
        """Повертає дату показника."""
        return self._date

    @property
    def value(self) -> float:
        """Повертає обсяг споживання."""
        return self._value

    @value.setter
    def value(self, value: float) -> None:
        """Встановлює скінченний невід'ємний обсяг споживання."""
        # Записуємо у внутрішнє поле: self.value = ... тут викликав би setter рекурсивно.
        self._value = _checked_amount("value", value)

    @property
    def tariff(self) -> float:
        """Повертає тариф за одиницю."""
        return self._tariff

    @tariff.setter
    def tariff(self, value: float) -> None:
        """Встановлює скінченний невід'ємний тариф."""
        self._tariff = _checked_amount("tariff", value)

    def cost(self) -> float:
        """Оголошує операцію обчислення вартості для підтипів."""
        raise NotImplementedError(f"{type(self).__name__} не визначає cost()")

    def _extra_state(self) -> tuple[tuple[str, float], ...]:
        """Повертає додаткові параметри підтипу для repr і порівняння."""
        return ()

    def _state(self) -> tuple[object, ...]:
        """Повертає повний стан об'єкта для порівняння."""
        return (self.meter, self.date, self.value, self.tariff, *self._extra_state())

    def __str__(self) -> str:
        """Повертає коротке подання для читача: «лічильник (дата): значення»."""
        return f"{self.meter} ({self.date.isoformat()}): {self.value:.2f}"

    def __repr__(self) -> str:
        """Повертає діагностичне подання з усіма параметрами."""
        extra = "".join(f", {name}={value!r}" for name, value in self._extra_state())
        return (
            f"{type(self).__name__}(meter={self.meter!r}, reading_date={self.date!r}, "
            f"value={self.value!r}, tariff={self.tariff!r}{extra})"
        )

    def __eq__(self, other: object) -> bool:
        """Порівнює показники одного конкретного типу за повним станом."""
        if not isinstance(other, Reading):
            return NotImplemented
        return type(self) is type(other) and self._state() == other._state()

    # Об'єкт змінюється через setter, тому не може бути ключем словника чи елементом множини.
    __hash__ = None  # type: ignore[assignment]

    def __lt__(self, other: object) -> bool:
        """Впорядковує показники за датою, потім за назвою лічильника."""
        if not isinstance(other, Reading):
            return NotImplemented
        return (self.date, self.meter) < (other.date, other.meter)


class ElectricityReading(Reading):
    """Показник електроенергії з нічною часткою за пільговим коефіцієнтом.

    cost = value × tariff × (1 − night_share) + value × tariff × night_share × night_coefficient.
    Типова нічна частка 0, тому для чотирьох полів CSV cost = value × tariff.
    """

    def __init__(
        self,
        meter: str,
        reading_date: date,
        value: float,
        tariff: float,
        night_share: float = 0.0,
        night_coefficient: float = 0.5,
    ) -> None:
        """Створює показник електроенергії й перевіряє нічні параметри."""
        super().__init__(meter, reading_date, value, tariff)
        self.night_share = night_share
        self.night_coefficient = night_coefficient

    @property
    def night_share(self) -> float:
        """Повертає частку нічного споживання (0..1)."""
        return self._night_share

    @night_share.setter
    def night_share(self, value: float) -> None:
        """Встановлює частку нічного споживання в межах 0..1."""
        self._night_share = _checked_fraction("night_share", value)

    @property
    def night_coefficient(self) -> float:
        """Повертає коефіцієнт нічного тарифу (0..1)."""
        return self._night_coefficient

    @night_coefficient.setter
    def night_coefficient(self, value: float) -> None:
        """Встановлює коефіцієнт нічного тарифу в межах 0..1."""
        self._night_coefficient = _checked_fraction("night_coefficient", value)

    def cost(self) -> float:
        """Обчислює вартість з урахуванням нічного споживання."""
        base = self.value * self.tariff
        return base * (1 - self.night_share) + base * self.night_share * self.night_coefficient

    def _extra_state(self) -> tuple[tuple[str, float], ...]:
        """Повертає нічну частку й коефіцієнт."""
        return (("night_share", self.night_share), ("night_coefficient", self.night_coefficient))


class WaterReading(Reading):
    """Показник води з додатковим тарифом водовідведення.

    cost = value × tariff + value × wastewater_tariff. Типовий тариф водовідведення 0,
    тому для чотирьох полів CSV cost = value × tariff.
    """

    def __init__(
        self,
        meter: str,
        reading_date: date,
        value: float,
        tariff: float,
        wastewater_tariff: float = 0.0,
    ) -> None:
        """Створює показник води й перевіряє тариф водовідведення."""
        super().__init__(meter, reading_date, value, tariff)
        self.wastewater_tariff = wastewater_tariff

    @property
    def wastewater_tariff(self) -> float:
        """Повертає тариф водовідведення за одиницю."""
        return self._wastewater_tariff

    @wastewater_tariff.setter
    def wastewater_tariff(self, value: float) -> None:
        """Встановлює скінченний невід'ємний тариф водовідведення."""
        self._wastewater_tariff = _checked_amount("wastewater_tariff", value)

    def cost(self) -> float:
        """Обчислює вартість води разом із водовідведенням."""
        return self.value * self.tariff + self.value * self.wastewater_tariff

    def _extra_state(self) -> tuple[tuple[str, float], ...]:
        """Повертає тариф водовідведення."""
        return (("wastewater_tariff", self.wastewater_tariff),)


@dataclass(frozen=True, order=True)
class MeterTotal:
    """Незмінний підсумок за одним лічильником: споживання та витрати."""

    meter: str
    consumption: float
    cost: float


@dataclass(frozen=True)
class ReadingSummary:
    """Незмінний підсумок обробки показників для звіту.

    frozen забороняє заміну полів; колекції зберігаються як tuple і frozenset.
    Самі показники в ``selected`` і ``max_reading`` залишаються об'єктами моделі.
    """

    count: int
    threshold: float
    selected: tuple[Billable, ...]
    metrics: tuple[tuple[str, float], ...]
    meters: frozenset[str]
    by_meter: tuple[MeterTotal, ...]
    total_cost: float
    max_reading: Billable | None
