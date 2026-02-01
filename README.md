# Telegram-бот для трекинга расходов

Минимальная структура проекта на aiogram с поддержкой `.env`, промптов, пайплайнов, тестов и данных.

## Быстрый старт
- Установите зависимости: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Создайте `.env` в корне:
  - `BOT_TOKEN=<ваш_токен>`
  - `ADMIN_CHAT_ID=<опционально_id_админа>`
- Запустите бота: `python main.py`

## Структура
- `main.py` — точка входа, поднимает `Bot` и `Dispatcher`.
- `app/config.py` — конфигурация через env и `.env`.
- `app/handlers/` — маршруты и логика команд.
- `prompts/` — шаблоны подсказок для моделей/LLM.
- `pipelines/` — описания/скрипты пайплайнов обработки данных.
- `data/raw`, `data/processed` — сырые и обработанные наборы данных (оставлены пустыми).
- `tests/` — юнит-тесты (пример заглушка).

## Развитие
- Добавьте хранилище (PostgreSQL/SQLite) и репозитории для расходов в `app/services/`.
- Расширьте пайплайны очистки/категоризации расходов в `pipelines/`.
- Добавьте полноценные e2e/юнит-тесты в `tests/` и используйте `pytest`.
# finscope
AI-powered Telegram bot for personal expense tracking and financial analytics.
