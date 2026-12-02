# Лабораторні роботи з Python

[![Python CI](https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304/actions/workflows/ci.yml?query=branch%3Amain)

Репозиторій: https://github.com/4iki40k/CPPT-lab-python-Hordiienko-KI-304

Python-частина курсу «Кросплатформні засоби програмування».
Студент: Hordiienko, група КІ-304, варіант 9 — комунальні показники.
Java-частина (лабораторні №1–№5) ведеться в окремому репозиторії:
https://github.com/4iki40k/CPPT-lab-java-Hordiienko-KI-304

## Організація репозиторію

Обрано варіант 2 з методички щодо Python Actions: окремий Public-репозиторій
для всіх Python-робіт. Гілка `main` захищена ruleset-ом: прямий push і видалення
заборонені, зміни надходять лише через Pull Request.

| Гілка | Призначення |
| --- | --- |
| `python/infra` | pyproject.toml, venv, pytest, ruff, wheel, CLI та CI |

Завдання й дефекти фіксуються через GitHub Issues з мітками `infra`, `feature`,
`test`, `docs`, `bug`. Правила ролей ШІ — у каталозі `ai/`.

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
```

Версії pytest, ruff, build, setuptools і wheel зафіксовано точно в `pyproject.toml`.
`kzp-infra --version` читає версію з метаданих установленого пакета, тому вона
збігається з `project.version`.

### Wheel у чистому середовищі

```bash
python3 -m venv .venv-wheel
.venv-wheel/bin/python -m pip install --no-deps dist/<wheel-файл>.whl
.venv-wheel/bin/python -m kzp_infra.cli --version
```

На Windows замість `.venv-wheel/bin/python` — `.\.venv-wheel\Scripts\python.exe`.

## GitHub Actions

`.github/workflows/ci.yml` запускається на push і pull_request. Матриця —
ubuntu-latest, windows-latest, macos-latest × Python 3.11 і 3.14. Кожен job
виконує ruff check, ruff format --check, pytest і `build --wheel`, встановлює
зібраний wheel з `--no-deps` в окреме чисте середовище, перевіряє `--version`
і публікує wheel як артефакт `wheel-<ОС>-py<версія>-<номер запуску>`.
Номер запуску не є версією пакета.
