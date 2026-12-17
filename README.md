# AI-agent-pk

Мультиагентное веб-приложение для подбора конфигураций ПК под бюджет и задачи с проверкой полной совместимости комплектующих, RAG-спецификациями, долговременной памятью с подтверждениями и собственным MCP-сервером.

## Архитектура и роли агентов

1. **Агент-подборщик (`PickerAgent`, `backend/app/agents/orchestrator.py`):**
   - Анализирует запрос пользователя (бюджет, задачи, разрешение/частоту монитора, предпочтения по брендам, уже купленные детали) и долговременную память.
   - Через локальный MCP-сервер вызывает `search_catalog` и `calculate_budget`, формируя 2–3 полные сборки (CPU, материнская плата, RAM, GPU, БП, корпус, SSD) или расчёт нехватки бюджета.
   - Записывает свои предложения в `.md`-файл обмена (`data/runtime/agent_exchange/<chat>_<turn>_picker.md`).
2. **Агент-проверяющий (`CheckerAgent`, `backend/app/agents/orchestrator.py`):**
   - Читает `.md`-файл от Подборщика, вызывает MCP-инструменты `verify_compatibility` и `search_specs`.
   - Проверяет сокет (CPU ↔ плата), поколение памяти (DDR4 ↔ DDR5), форм-фактор платы и длину видеокарты в корпусе, запас мощности БП и узкие места (CPU/GPU bottleneck под монитор).
   - Пишет итоговое заключение в `data/runtime/agent_exchange/<chat>_<turn>_checker.md`.
3. **Координатор (опционально Yandex Cloud LLM):**
   - При наличии `YANDEX_API_KEY` и `YANDEX_FOLDER_ID` использует `yandexgpt-lite` для быстрых RAG-ответов и `qwen3.6-35b-a3b` для финального комментария сборок, ведя учёт токенов и стоимости; при отсутствии ключей формирует детерминированный отчёт строго по данным MCP и RAG.

## Собственный MCP-сервер (`app.mcp.server`)

JSON-RPC 2.0 сервер по `stdio` (`backend/app/mcp/server.py`, клиент `backend/app/mcp/client.py`) предоставляет 4 инструмента:
- `search_catalog` — поиск по [data/components.csv](data/components.csv) (50 комплектующих по 7 категориям, цены RUB и магазины DNS / Ситилинк / М.Видео).
- `calculate_budget` — сверка ID с каталогом, расчёт стоимости докупаемых деталей, остатка или нехватки бюджета.
- `verify_compatibility` — проверка сокетов, DDR4/DDR5, длины GPU в корпусе, мощности БП и баланса CPU/GPU.
- `search_specs` — поиск по RAG-индексу спецификаций со ссылками на документ и страницу.

## RAG: документы и построение индекса

- Исходная документация: `data/docs/*.md` — **19 документов, 105 страниц** (процессоры Intel/AMD, матрицы совместимости CPU для каждой платы, размеры/форм-факторы корпусов, питание и габариты GPU, мощность и разъёмы БП, память DDR4/DDR5, SSD NVMe, баланс под монитор, методика бюджета).
- Пересборка индекса [data/rag_index.json](data/rag_index.json):
  ```bash
  backend/.venv/bin/python scripts/build_rag_index.py
  ```
- Ответы содержат название документа, номер страницы, раздел и ссылку `spec_url`; если данных в базе нет, система явно сообщает об этом.

## Память, подтверждения и безопасность

- **Долговременная память:** хранится в `data/runtime/user_memory.json`, сохраняется между диалогами и перезапусками; доступна для просмотра, редактирования и удаления в левой панели UI (`/api/memory`).
- **Подтверждения (`ApprovalService`):** запись в долговременную память из чата возможна только через `PendingAction` и явное нажатие **«Подтвердить»** / **«Отклонить»** в интерфейсе (`/api/actions/{id}/confirm|reject`).
- **Защита от промпт-инъекций (`app.security.guard`):** проверка входящих сообщений пользователя, санитизация чанков RAG и ответов MCP-инструментов, маскировка секретов в логах (`redact_secrets`).
- **Надёжность и расходы (`RunTracker`):** таймауты (`AGENT_TIMEOUT_S`), лимиты шагов (`MAX_AGENT_STEPS`) и токенов (`MAX_AGENT_TOKENS`), учёт длительности и примерной стоимости в рублях.

## Ограничения

- Каталог содержит фиксированный срез из 50 комплектующих в рублях (цены обновляются вручную в `data/components.csv`).
- Физические габариты и TDP в `HARDWARE_SPECS` покрывают модели из текущего каталога.
- Для LLM-синтеза на базе Yandex Cloud требуются `YANDEX_API_KEY` и `YANDEX_FOLDER_ID`; без них приложение работает в полностью детерминированном режиме на MCP + RAG.

## Быстрый запуск

```bash
# 1. Backend
cd backend
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt
cp .env.example .env
.venv/bin/uvicorn app.main:app --reload --port 8000

# 2. Frontend
cd frontend
npm ci
npm run dev -- --port 5173
```

## Тесты и линтер

```bash
backend/.venv/bin/ruff check .
backend/.venv/bin/ruff format --check .
backend/.venv/bin/pytest backend/tests tests -v
npm --prefix frontend run build
```
