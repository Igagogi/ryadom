# Рядом

«Рядом» — веб-приложение для родителей детей 2–6 лет. Оно помогает подобрать спокойный ответ на сложную ситуацию, идею занятия или сказку.

## Что умеет приложение

- **Рекомендации** — практические шаги для родителя с учётом описанной ситуации.
- **Занятия** — идеи игр и занятий для ребёнка.
- **Сказки** — персонализированные истории.

## Технологии

- **Python и FastAPI** — HTTP API и запуск приложения.
- **Pydantic** — проверка входных данных и ответов AI.
- **SQLAlchemy и PostgreSQL** — работа с пользователями и готовыми сценариями.
- **Alembic** — миграции базы данных.
- **HTML, CSS и JavaScript** — статический интерфейс в `frontend/`.
- **Cloud.ru Foundation Models** — AI-провайдер, выбираемый настройкой приложения.

## Как устроен запрос

```text
Frontend → FastAPI Router → Service → AIService / Repository → PostgreSQL
```

Router принимает HTTP-запрос. Service выполняет логику сценария. Repository читает и сохраняет данные. Schema проверяет структуру данных. AIService отправляет запрос выбранному LLM-провайдеру и проверяет его ответ.

## Основные папки

- `app/routers/` — API-маршруты.
- `app/service/` — логика сценариев и пользователей.
- `app/repository/` — доступ к данным.
- `app/schemas/` — Pydantic-схемы запросов и ответов.
- `app/ai/` — AIService, провайдеры и промпты.
- `app/db/` и `alembic/` — модели базы данных и миграции.
- `frontend/` — HTML, CSS, JavaScript и изображения.
- `tests/` — автоматические тесты.

## Локальный запуск в Windows PowerShell

Нужны Python 3.13 и доступный PostgreSQL.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Заполните `.env` локальными параметрами PostgreSQL и Cloud.ru. Не добавляйте секреты в Git. Для базы укажите `DATABASE_URL` в формате SQLAlchemy PostgreSQL URL. Для AI выберите `AI_PROVIDER=cloudru`, задайте `CLOUDRU_API_KEY`; `CLOUDRU_MODEL` по умолчанию — `GigaChat/GigaChat-4-708B-A41`.

Запустите приложение:

```powershell
uvicorn app.main:app --reload
```

FastAPI раздаёт интерфейс и API на `http://127.0.0.1:8000`; документация API доступна по `/docs`.

## Docker Compose

Compose запускает API и PostgreSQL. Перед запуском заполните локальный `.env`. Сервис API получает `AI_PROVIDER`, `CLOUDRU_API_KEY` и `CLOUDRU_MODEL` из переменных окружения Compose; ключ храните только в локальном `.env` или окружении запуска. Compose также подключает API к внешней сети `ai-business-desk-prod_llm-proxy-network`, которая должна существовать.

```powershell
docker compose up --build
```

## Тесты и Ruff

```powershell
pytest
ruff check .
```

Тесты используют отдельную тестовую базу, настроенную через `tests/.env.test`. Убедитесь, что она не совпадает с основной базой. Команда Ruff требует, чтобы Ruff был установлен в активном окружении.
