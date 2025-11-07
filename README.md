# Telegram AI Bot (aiogram + Polza AI via OpenAI SDK)

Небольшой Telegram‑бот на aiogram 3 с контекстом диалога, сменой стиля ответа и логированием метрик/стоимости. Интеграция с Polza AI через OpenAI‑совместимый SDK.

## Запуск
- Скопируйте `.env.example` в `.env` и заполните ключи.
- Создайте окружение и установите зависимости (Windows):
  - `python -m venv .venv`
  - `.\.venv\Scripts\activate`
  - `pip install -r requirements.txt`
- Запустите бота: `python bot.py`

## Команды
- `/start` — приветствие и восстановление меню команд
- `/help` — краткая справка по доступным командам
- `/reset` — очистить контекст диалога
- `/reset_last N` — удалить последние N сообщений из истории
- `/style [brief|balanced|creative]` — сменить стиль ответа
- Текст: `очистить контекст` — альтернативный способ очистки

## Как работает
- Контекст (история диалога) хранится на пользователя, лимит — 10 сообщений.
- Стили ответов задаются системным промптом: `brief`, `balanced`, `creative`.
- Индикатор печати включается на время генерации ответа.
- Логи в `logs/app.log` содержат параметры запроса, usage токены, `approx_cost_usd`, `style`, `request_id`. Ошибки пишутся в `logs/errors.log`.

## Конфигурация (.env)
- `BOT_TOKEN` — токен Telegram бота
- `POLZA_AI_API_KEY` — ключ Polza AI
- `POLZA_BASE_URL` — базовый URL Polza API (OpenAI‑совместимый)
- `POLZA_MODEL` — модель по умолчанию (например, `gpt-4.1-mini`)
- `POLZA_TIMEOUT` — таймаут запроса, сек
- `DEFAULT_TEMPERATURE` — температура по умолчанию
- `DEFAULT_MAX_TOKENS` — максимальная длина ответа по умолчанию

## Логи
- `logs/app.log` — параметры, usage, стоимость (≈), стиль, request_id
- `logs/errors.log` — ошибки/исключения

## Проверка
- После запуска проверьте, что в Telegram меню содержит: `/start`, `/help`, `/reset`, `/reset_last`, `/style`.
- Отправьте несколько сообщений и убедитесь, что ответы учитывают контекст.
- Проверьте `logs/app.log` — должны появляться поля `usage_*`, `approx_cost_usd`, `style`, `request_id`.

## Сборка архива для сдачи
Готовим zip `telegram-ai-bot-submission.zip` с необходимыми файлами:
- `bot.py`, `api_client.py`, `config.py`, `context_manager.py`
- `requirements.txt`, `README.md`, `.env.example`
- `logs/.gitkeep` (для структуры логов)

## Примечания
- Ключи хранятся только в `.env`. Не коммитьте его.
- Стоимость (`approx_cost_usd`) рассчитывается приближённо на основе примерных тарифов.