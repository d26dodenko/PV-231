# Casino — лабораторная работа № 3

![Casino CI — локальный прогон пройден](evidence/ci-status.svg)

[Отчёт](Лабораторная%20работа%20№%203.md) · [Workflow GitHub Actions](.github/workflows/ci.yml) · [Журнал штатного прогона](evidence/ok.txt)

## Локальный запуск

Из папки `Lab_3` в PowerShell. Нужен Python 3.13.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe ci/local_ci.py
```

Скрипт читает команды и зависимости из `ci.yml`. Локально он использует установленные Python и Chromium и сохраняет артефакты на диск. Исходники Casino лежат в `app/`. Тесты запускают их с SQLite в памяти и своим игроком, поэтому PostgreSQL, действующие аккаунты и реальные платежи не нужны.

## Воспроизведение отказов

```powershell
.\.venv\Scripts\python.exe ci/demo_gates.py unit
.\.venv\Scripts\python.exe ci/demo_gates.py integration
.\.venv\Scripts\python.exe ci/demo_gates.py coverage
.\.venv\Scripts\python.exe ci/demo_gates.py security
.\.venv\Scripts\python.exe ci/demo_gates.py e2e
```

Каждая команда запускает CI во временной копии лабораторной и должна завершиться с кодом 1. В примере `security` проверяется синтетический отчёт Bandit с одной находкой HIGH. `e2e` запускает сценарий с известным дефектом баланса из ЛР № 2 в режиме `--runxfail`. Чтобы сохранить артефакты повторного прогона, добавьте `--evidence ПАПКА`.

Трассу упавшего браузерного теста можно открыть локально.

```powershell
.\.venv\Scripts\python.exe -m playwright show-trace evidence/trace.zip
```

## Бейдж GitHub Actions и защита main

Текущий бейдж показывает сохранённый локальный прогон. Для удалённого CI в шаблоне указывается `OWNER/REPO` целевого репозитория.

```markdown
[![Casino CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)
```

В ПВ-231 лабораторная лежит в `TestingPS/Lab_3`. Для учебного прогона на GitHub перенесите содержимое этой папки в корень отдельного репозитория, включая `.github`. GitHub Actions ищет workflow в корневой папке `.github/workflows`. Он запускается на `push` и `pull_request`. В классической настройке GitHub `Settings → Branches → Branch protection rules` для `main` включаются `Require a pull request before merging` и `Require status checks to pass before merging`. После первого запуска в списке проверок доступны `unit + lint`, `integration + coverage`, `security`, `e2e (Chromium)`, `build` и `release candidate`. Включить правило может пользователь с правами на настройки репозитория. В лабораторной стадии проверены локально. [GitHub Docs — branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule) · [GitHub Docs — status badge](https://docs.github.com/en/actions/monitoring-and-troubleshooting-workflows/monitoring-workflows/adding-a-workflow-status-badge)
