# AI-agent-pk

Веб-приложение с ИИ-агентами для подбора и проверки сборки ПК: спрашивает бюджет и имеющиеся
детали, предлагает варианты сборки и проверяет совместимость.

> Статус: MVP. Сейчас на месте агентов стоят заглушки (`backend/app/agents/stubs.py`).

## Стек

- **Backend:** FastAPI, Pydantic
- **Frontend:** Vue 3, TypeScript, Vite

## Архитектура

```
Vue UI ──HTTP──▶ FastAPI ──▶ BuildService ──▶ Picker  (агент-подборщик)
                                          ├──▶ Checker (агент-проверяющий)
                                          └──▶ Catalog (CSV → MCP-сервер)
```

### Как подключить своего агента

Реализуй интерфейс из `backend/app/agents/contracts.py` (`Catalog`, `Picker` или `Checker`)
и укажи свой класс в `backend/.env`:

```
PICKER_CLASS=app.agents.picker:RagPicker
```

Если конструктор принимает аргумент `catalog`, туда автоматически придёт подключённый каталог.

## Запуск

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload        # http://localhost:8000/docs

# frontend (в другом терминале)
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

## API

| Метод | Путь                   | Что делает                                              |
| ----- | ---------------------- | ------------------------------------------------------- |
| GET   | `/api/health`          | проверка, что сервер жив                                |
| GET   | `/api/parts`           | каталог деталей (`?category=cpu`)                       |
| POST  | `/api/builds`          | подбор сборок по бюджету и имеющимся деталям            |
| GET   | `/api/demo/{scenario}` | тестовые ответы: `compatible`, `socket_conflict`        |

## Проверки

```bash
cd backend && ruff check . && ruff format --check . && pytest
cd frontend && npm run lint && npm run build
```

## Команда

- Глеб — веб-интерфейс и подключение агентов
- Дима — каталог и MCP-сервер
- Серёжа — агент-подборщик с RAG
