# AI-agent-pk

Веб-приложение и набор агентов для подбора комплектующих ПК и проверки их совместимости.

## Структура проекта

- `backend/` — API на FastAPI, сервисы сборки (`BuildService`), агенты подбора (включая RAG-пикер) и проверки совместимости, тесты (`backend/tests/`).
- `frontend/` — веб-интерфейс на Vue 3 + TypeScript + Vite.
- `data/components.csv` — каталог комплектующих (процессоры, материнские платы, видеокарты) с сокетами и ссылками на официальную документацию.
- `tests/test_compatibility.py` — базовые тесты совместимости процессоров и материнских плат по сокету.
- `ruff.toml` — конфигурация линтера и форматтера `ruff`.
- `.pre-commit-config.yaml` — конфигурация `pre-commit` хуков (форматирование, линтинг, проверка коммитов).
- `.github/workflows/ci.yml` — CI-пайплайн GitHub Actions.

## Быстрый старт

### 1. Backend

```bash
cd backend
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt
cp .env.example .env
.venv/bin/uvicorn app.main:app --reload --port 8000
```

После запуска API доступно на `http://localhost:8000`, Swagger UI — на `http://localhost:8000/docs`.

Основные эндпоинты (`/api`):
- `GET /api/health` — проверка состояния сервиса;
- `GET /api/parts` — список комплектующих (с опциональным фильтром `category`);
- `POST /api/builds` — подбор сборки с учётом бюджета и уже имеющихся комплектующих;
- `GET /api/demo/{scenario}` — тестовые сценарии (`compatible`, `socket_conflict`).

### 2. Frontend

```bash
cd frontend
npm ci
npm run dev
```

Интерфейс будет доступен на `http://localhost:5173/`.

## Тесты

Запуск тестов каталога и совместимости в корне:

```bash
backend/.venv/bin/pytest tests/ -v
```

Запуск тестов backend:

```bash
cd backend
.venv/bin/pytest -v
```

## Линтинг и pre-commit

Установка и активация хуков:

```bash
pip install pre-commit
pre-commit install --install-hooks
pre-commit install --hook-type commit-msg
```

Ручная проверка `ruff`:

```bash
ruff check .
ruff format --check .
```
