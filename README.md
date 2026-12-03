# Лабораторні роботи з Python

[![Python CI](https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304/actions/workflows/ci.yml?query=branch%3Amain)

Репозиторій: https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304

Python-частина курсу «Кросплатформні засоби програмування».
Студент: Hordiienko, група КІ-304, варіант 9 — комунальні показники.
Java-частина (лабораторні №1–№5) ведеться в окремому репозиторії:
https://github.com/4iki40k/CPPT-lab-java-Hordiienko-KI-304

| Етап | Версія пакета | Git-тег | Пакет |
| --- | --- | --- | --- |
| Інфраструктура | 0.1.0 | [v1](https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304/tree/v1) | `kzp_infra` |
| Лабораторна №6 | 0.2.0 | [v2](https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304/tree/v2) | `kzp_lab06` |
| Лабораторна №7 | 0.3.0 | [v3](https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304/tree/v3) | `kzp_lab07` |

Тег `vN` позначає N-й прийнятий етап Python-репозиторію; версія пакета
зберігається в `pyproject.toml` і повертається ключем `--version`.

## Організація репозиторію

Обрано варіант 2 з методички щодо Python Actions: окремий Public-репозиторій
для всіх Python-робіт. Гілка `main` захищена ruleset-ом: прямий push і видалення
заборонені, зміни надходять лише через Pull Request.

| Гілка | Призначення |
| --- | --- |
| `python/infra` | pyproject.toml, venv, pytest, ruff, wheel, CLI та CI |
| `python/lab06` | Лабораторна №6: обробка CSV засобами Python |
| `python/lab07` | Лабораторна №7: об'єктно-орієнтована обробка даних |

Завдання й дефекти фіксуються через GitHub Issues з мітками `infra`, `feature`,
`test`, `docs`, `bug`. Правила ролей ШІ — у каталозі `ai/`.

## Лабораторна №6: обробка CSV

Варіант 9 — комунальні показники. Програма читає CSV, перетворює поля на типи,
відбирає записи зі споживанням понад поріг, будує множину лічильників і словники
сум, записує детермінований текстовий звіт і виводить його в консоль.
Вхідний файл не змінюється.

### Формат CSV

UTF-8, роздільник — кома, перший рядок — заголовок рівно з чотирма стовпцями
(порядок довільний, крайові пробіли ігноруються):

| Поле | Тип після читання | Правило |
| --- | --- | --- |
| `meter` | `str` | Непорожній, крайові пробіли прибираються |
| `date` | `datetime.date` | Календарна дата ISO `YYYY-MM-DD` |
| `value` | `float` | Скінченне, не від'ємне, десяткова крапка |
| `tariff` | `float` | Скінченне, не від'ємне, десяткова крапка |

```text
meter,date,value,tariff
Електроенергія,2026-09-01,120.5,4.32
"Вода, гаряча",2026-09-01,3.2,98.5
```

Поле з комою береться в лапки; його розбирає `csv.DictReader`, а не `split(",")`.
Файл лише із заголовком — коректний порожній набір. Повністю порожній файл,
відсутній, зайвий або повторений стовпець, відсутнє чи порожнє значення,
хибне число, NaN, нескінченність, від'ємне число або хибна дата дають `DataError`
з номером фізичного рядка й назвою поля; першопричина зберігається в `__cause__`.
Порожні рядки пропускаються. Повні дублікати рядків не відкидаються й входять
у суми двічі; множина лічильників їх усуває.

Контрольні файли: `data/input.csv` (7 записів: повтори лічильників, назви з комою,
нульове споживання, граничне `value = 50.0`), `data/empty.csv` (лише заголовок),
`data/broken.csv` (нечислове значення в рядку 3).

### Модулі `src/kzp_lab06/`

| Модуль | Відповідальність |
| --- | --- |
| `errors.py` | `DataError(ValueError)` з атрибутами `row`, `field`, `reason` |
| `loader.py` | `load_records`, перевірка заголовка, перетворення полів у `ReadingRecord` (TypedDict) |
| `analysis.py` | Відбір `value > threshold`, `unique_meters`, `totals_by_meter`, `total_cost`, `max_reading`, `make_summary` |
| `reporting.py` | `format_report` (текст) і `write_report` (`with`, `Path.open`, UTF-8, LF) |
| `cli.py` | Аргументи, межа обробки помилок, коди завершення |

`loader` не друкує звіт, `analysis` не відкриває файлів, `reporting` не читає CSV.
`make_summary(records, *metrics, threshold=50.0, **labels)` підсумовує вибрані
метрики (`value`, `tariff`, `cost`) для відібраних записів; `labels` задають підписи.
Невідома метрика або підпис для невибраної метрики дають `ValueError`; якщо
відбір порожній, метрики дорівнюють 0.0.

### Запуск

```bash
python -m kzp_lab06.cli data/input.csv out/summary.txt
kzp-lab06 data/input.csv out/summary.txt --threshold 100
kzp-lab06 --version
```

Поріг за замовчуванням — 50.0, відбір строгий: запис рівно 50.0 не входить.
Каталог звіту створюється автоматично, наявний файл перезаписується; вхідний
і вихідний файли мають бути різними. Коди завершення: `0` — звіт записано,
`1` — помилка даних або файлу (повідомлення в stderr, звіт не створюється),
`2` — неправильні аргументи. Консольний вивід і stderr перемикаються на UTF-8.

Звіт для `data/input.csv`:

```text
Комунальні показники — варіант 9
Записів: 7
Поріг споживання: 50.00
Понад поріг: 2
  Електроенергія (2026-09-01): 120.50
  Електроенергія (2026-10-01): 133.25
Сума понад поріг: 253.75
Вартість понад поріг: 1096.20
Лічильники (3): Вода, гаряча; Вода, холодна; Електроенергія
Споживання за лічильниками:
  Вода, гаряча: 3.20
  Вода, холодна: 13.90
  Електроенергія: 303.75
Вартість за лічильниками:
  Вода, гаряча: 315.20
  Вода, холодна: 499.57
  Електроенергія: 1312.20
Загальна вартість споживання: 2126.97
Найбільший показник: Електроенергія (2026-10-01): 133.25
```

Відібрані записи впорядковано за датою й лічильником, словники — за назвою
лічильника, тому звіт не залежить від порядку рядків CSV. Вартість — `value × tariff`;
обчислення в `float`, форматування — два знаки. Для `data/broken.csv`:

```text
Помилка даних: Рядок 3, поле value: має бути числом, отримано 'три'
```

## Лабораторна №7: об'єктна модель

Словникові записи лабораторної №6 замінено об'єктами з власною поведінкою.
CSV, контрольні файли, аргументи CLI, коди завершення й текст звіту не змінилися.
Пакет `kzp_lab06` залишено як еталон для порівняння звітів.

```text
Billable (Protocol: meter, date, value, tariff, cost())
        ⋮ структурна відповідність
Reading — @property value/tariff із setter, meter/date лише для читання
    ├── ElectricityReading — night_share, night_coefficient
    └── WaterReading       — wastewater_tariff
MeterTotal, ReadingSummary — @dataclass(frozen=True)
```

| До (ЛР6) | Після (ЛР7) |
| --- | --- |
| `dict` / `ReadingRecord` | Екземпляр `ElectricityReading` або `WaterReading` |
| Перевірки значень у loader | Інваріанти в setter-ах і конструкторі моделі |
| `value * tariff` у функції analysis | Поліморфний `reading.cost()` |
| Словник підсумку | `ReadingSummary` і `MeterTotal` (frozen dataclass) |

### Модель (`models.py`)

- `Reading(meter, reading_date, value, tariff)` — `value` і `tariff` мають setter:
  скінченне невід'ємне число (0 допустимо; `bool`, рядок, NaN, нескінченність,
  від'ємне — `InvalidReadingError` з полем, стан не змінюється). `meter` обрізається
  й не може бути порожнім, `date` — `datetime.date`; обидва без setter-а.
  `cost()` у базовому класі — `NotImplementedError`.
- `ElectricityReading`: `value × tariff × (1 − night_share) + value × tariff × night_share × night_coefficient`,
  частка й коефіцієнт у межах 0..1 (типово 0 і 0.5).
- `WaterReading`: `value × tariff + value × wastewater_tariff` (типово 0).
- З типовими параметрами обидві формули дають `value × tariff`, тому CSV із чотирма
  полями дає ту саму вартість, що й у ЛР6. Різницю формул показують тести.
  Це навчальні формули, а не фактичні тарифи постачальників.
- `__str__` — «лічильник (дата): значення» (рядок звіту), `__repr__` — тип і всі
  параметри (відтворює рівний об'єкт), `__eq__` — той самий конкретний клас і повний стан,
  `NotImplemented` для інших типів. Об'єкти змінні, тому `__hash__ = None`.
  `__lt__` впорядковує за датою й назвою лічильника.
- `MeterTotal(meter, consumption, cost)` — `frozen=True, order=True`, витрати за лічильником.
- `ReadingSummary` — `frozen=True`; колекції зберігаються як `tuple` і `frozenset`.

### Підтипи й фабрика

`loader.reading_type` вибирає підтип за назвою лічильника без урахування регістру:
префікс «електр» → `ElectricityReading`, «вода» → `WaterReading`. Інші назви
(наприклад, «Газ») відхиляються `DataError` у полі `meter`. Це єдине місце, де код
знає конкретні класи; `analysis.py` працює лише через протокол `Billable`
і не викликає `isinstance` (перевірено тестом за AST модуля). Сторонній клас,
що лише має потрібні властивості й `cost()`, теж обробляється — качина типізація.

Порушення інваріанта моделі loader перетворює на `DataError` з номером рядка,
полем і `InvalidReadingError` у `__cause__`.

### Безпечний запис звіту

`SafeReportWriter` — власний контекстний менеджер: пише в тимчасовий файл поруч
із цільовим і після успішного блоку замінює ним звіт через `os.replace`. Якщо в блоці
виник виняток, файл закривається, тимчасовий файл видаляється, старий звіт не змінюється,
а виняток не пригнічується.

### Запуск

```bash
python -m kzp_lab07.cli data/input.csv out/summary-lab07.txt
kzp-lab07 data/input.csv out/summary-lab07.txt --threshold 100
kzp-lab07 --version
```

Аргументи, коди завершення й текст звіту — як у лабораторній №6.

## Середовище

Потрібен Python 3.11 або новіший (локально перевірено на 3.14).

macOS або Ubuntu:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Якщо політика PowerShell забороняє активацію, використовуйте
`.\.venv\Scripts\python.exe -m ...` без активації.

## Перевірки

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m build --wheel
python -m kzp_infra.cli --version
python -m kzp_lab06.cli data/input.csv out/summary.txt
python -m kzp_lab07.cli data/input.csv out/summary-lab07.txt
```

Версії pytest, ruff, build, setuptools і wheel зафіксовано точно в `pyproject.toml`.
`kzp-infra --version` читає версію з метаданих установленого пакета, тому вона
збігається з `project.version`.

### Wheel у чистому середовищі

```bash
python3 -m venv .venv-wheel
.venv-wheel/bin/python -m pip install --no-deps dist/<wheel-файл>.whl
.venv-wheel/bin/python -m kzp_infra.cli --version
.venv-wheel/bin/python -m kzp_lab06.cli data/input.csv out/wheel-summary.txt
```

На Windows замість `.venv-wheel/bin/python` — `.\.venv-wheel\Scripts\python.exe`.

## GitHub Actions

`.github/workflows/ci.yml` запускається на push і pull_request. Матриця —
ubuntu-latest, windows-latest, macos-latest × Python 3.11 і 3.14. Кожен job
виконує ruff check, ruff format --check, pytest і `build --wheel`, встановлює
зібраний wheel з `--no-deps` в окреме чисте середовище, перевіряє `--version`
і публікує wheel як артефакт `wheel-<ОС>-py<версія>-<номер запуску>`.
Встановлений з wheel CLI лабораторної №6 запускається на контрольному, порожньому
й пошкодженому CSV: перевіряються рядки звіту, код 1 і повідомлення з номером рядка.
CLI лабораторної №7 з того самого wheel запускається на тих самих файлах і порогах
0, 50, 120.5, 200; `diff` підтверджує, що звіти й повідомлення про помилку збігаються
зі звітами лабораторної №6.
Звіти публікуються як артефакт `reports-<ОС>-py<версія>-<номер запуску>`.
Номер запуску не є версією пакета.

## Тести

`tests/test_infra_cli.py` — CLI інфраструктури. Для лабораторної №6:

| Файл | Що перевіряє |
| --- | --- |
| `test_lab06_loader.py` | Типи полів, кома в лапках, нормалізація, порожній і лише-заголовок CSV, стовпці, відсутні й зайві значення, хибні числа й дати з `__cause__`, від'ємні, NaN, CRLF, не-UTF-8, незмінність входу |
| `test_lab06_analysis.py` | Строгий поріг, порожній відбір, множина, словники, дублікати, максимум і рівність, `make_summary` з `*args`, типовим параметром і `**kwargs` |
| `test_lab06_reporting.py` | Повний текст звіту, порожній звіт, незалежність від порядку рядків, запис UTF-8/LF, створення каталогу, перезапис |
| `test_lab06_cli.py` | Коди 0/1/2, stdout і файл, `--threshold`, `--version`, запуск `python -m`, імпорт без запуску |

Для лабораторної №7:

| Файл | Що перевіряє |
| --- | --- |
| `test_lab07_models.py` | Setter: коректне, нульове, граничні та хибні значення без зміни стану; read-only поля; формули підтипів і межі параметрів; `__str__`, `__repr__`, `__eq__`, дублікати, нехешованість, `__lt__`; frozen dataclass; протокол |
| `test_lab07_loader.py` | Фабрика підтипів, невідомий лічильник, інваріант моделі → `DataError` з cause, порожній вхід, хибні рядки, дублікати |
| `test_lab07_analysis.py` | Відбір, множина, `MeterTotal`, поліморфний `cost()`, качина типізація стороннього класу, `ReadingSummary`, відсутність `isinstance` в analysis |
| `test_lab07_reporting.py` | Звіт ЛР7 = звіт ЛР6, `SafeReportWriter`: заміна, закриття й відкат при винятку, каталог замість файла |
| `test_lab07_compat.py` | Однакові звіти ЛР6/ЛР7 на контрольних файлах, 36-рядковому CSV і різних порогах; однакова помилка CLI |
| `test_lab07_cli.py` | Ті самі сценарії CLI, що й для ЛР6 |
