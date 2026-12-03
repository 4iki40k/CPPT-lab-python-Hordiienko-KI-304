"""Порівняння словникової (ЛР6) та об'єктної (ЛР7) моделей на однакових даних."""

from pathlib import Path

import pytest
from conftest import DATA, HEADER

import kzp_lab06.cli as lab06
import kzp_lab07.cli as lab07
from kzp_lab06.analysis import totals_by_meter as dict_totals
from kzp_lab06.loader import load_records
from kzp_lab07.analysis import totals_by_meter as object_totals
from kzp_lab07.loader import load_readings

EXTRA_CSV = HEADER + "".join(
    f'"Вода, холодна",2026-{month:02d}-15,{month * 7.25},35.94\n'
    f"електроенергія,2026-{month:02d}-28,{month * 19.5},4.32\n"
    f"Електроенергія,2026-{month:02d}-28,{month * 19.5},4.32\n"
    for month in range(1, 13)
)


@pytest.mark.parametrize("name", ["input.csv", "empty.csv"])
@pytest.mark.parametrize("threshold", [0.0, 3.2, 50.0, 120.5, 200.0])
def test_reports_are_identical_for_control_files(name: str, threshold: float) -> None:
    """Перевіряє однаковий звіт обох моделей на контрольних файлах і різних порогах."""
    path = DATA / name

    assert lab07.build_report(path, threshold) == lab06.build_report(path, threshold)


@pytest.mark.parametrize("threshold", [0.0, 50.0, 100.0])
def test_reports_are_identical_for_larger_file(tmp_path: Path, threshold: float) -> None:
    """Перевіряє збіг звітів на 36 записах із дублікатами та різним регістром назв."""
    path = tmp_path / "year.csv"
    path.write_text(EXTRA_CSV, encoding="utf-8")

    assert lab07.build_report(path, threshold) == lab06.build_report(path, threshold)


def test_same_records_in_both_models() -> None:
    """Перевіряє поле за полем, що об'єкти містять ті самі значення, що й словники."""
    records = load_records(DATA / "input.csv")
    readings = load_readings(DATA / "input.csv")

    assert [(r["meter"], r["date"], r["value"], r["tariff"]) for r in records] == [
        (r.meter, r.date, r.value, r.tariff) for r in readings
    ]
    assert {item.meter: item.consumption for item in object_totals(readings)} == dict_totals(
        records
    )


def test_cli_error_is_identical(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє однаковий код і повідомлення для пошкодженого CSV."""
    broken = str(DATA / "broken.csv")

    code6 = lab06.main([broken, str(tmp_path / "6.txt")])
    err6 = capsys.readouterr().err
    code7 = lab07.main([broken, str(tmp_path / "7.txt")])
    err7 = capsys.readouterr().err

    assert code6 == code7 == 1
    assert err7 == err6
