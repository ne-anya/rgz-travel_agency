# rgz-travel_agency
РГЗ по дисциплине «Разработка программных приложений». Вариант 21 - Турагентство.

[![CI/CD](https://github.com/ne-anya/rgz-travel_agency/actions/workflows/pipeline.yml/badge.svg?branch=main)](https://github.com/ne-anya/rgz-travel_agency/actions/workflows/pipeline.yml)

## Запуск приложения

Сборка и запуск контейнеров:

```powershell
docker compose up --build -d
```

Документация API: http://localhost:8000/docs

Остановка приложения:

```powershell
docker compose down
```

## Запуск тестов

```powershell
python -m pytest -v
```

## Проверка качества кода

```powershell
python -m ruff check .
```

## Защита основной ветки

Изменения в ветку main вносятся через Pull Request
после успешного прохождения обязательных проверок CI/CD.