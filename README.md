# Ihor Boost — Life-OS

Telegram Bot + Telegram Mini App. Русский интерфейс, тёмный slate/teal дизайн, SQLite, LLM-парсер и коуч.

## Что реализовано в стартовом репозитории

- Адаптивный Mini App с нижней навигацией: Главная, Питание, Состояние, Скиллы.
- Экран тренировок в стиле предоставленного референса: выполненные упражнения, отдых/пропуск, история 7 дней.
- ЦНС и Организм: 9 ежедневных вопросов с ползунками 0–100.
- Скиллы: создание навыка, периодичность, отметка выполнения.
- Главный быстрый ввод: текст/голос (голосовая запись в браузере через MediaRecorder, если поддерживается).
- API FastAPI, SQLite и сохранение событий/снапшотов.
- LLM-парсер и коуч через OpenAI-compatible Chat Completions API.
- Telegram-бот для быстрого текстового ввода и кнопки открытия Mini App.
- `.env.example`; секреты не хранятся в Git.

## Требования

- Python 3.11+
- Токен Telegram Bot от BotFather
- API key и endpoint совместимого с OpenAI Chat Completions сервиса (если нужен ИИ)

## Локальный запуск

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux

uvicorn app.main:app --reload
```

Откройте http://127.0.0.1:8000

Без API-ключа приложение работает в режиме ручного ввода; ИИ-парсинг и ИИ-коуч будут сообщать, что нужно настроить API.

## Настройка Gemini API

Проект подключается напрямую к **Google Gemini Developer API** через Google AI Studio.

1. Создай новый ключ на [Google AI Studio API keys](https://aistudio.google.com/app/apikey).
2. Открой `.env` и заполни:

```env
GEMINI_API_KEY=твой_новый_секретный_ключ
GEMINI_MODEL=gemini-2.5-flash
```

Ключ остаётся только на сервере. Не вставляй его в `app/static`, исходный код или GitHub. Если ключ уже отправлялся в чат или публиковался, отзови его и создай новый. Номер проекта Google Cloud не требуется для стандартного вызова Gemini Developer API с ключом AI Studio.

Официальная документация: [Gemini API — Get started](https://ai.google.dev/gemini-api/docs/get-started).

## Telegram

1. Создайте бота через `@BotFather`, получите токен.
2. Разместите приложение на HTTPS-хостинге (например, Render, Railway или VPS).
3. Укажите публичный адрес в `WEBAPP_URL`.
4. Укажите `BOT_TOKEN` в `.env`.
5. Запустите бота отдельным процессом:

```bash
python -m app.bot
```

В BotFather задайте домен Mini App через `/setdomain`. Для production используйте HTTPS.

## API endpoints

- `GET /api/dashboard?date=YYYY-MM-DD`
- `POST /api/quick-log`
- `POST /api/sleep`
- `POST /api/workout/status`
- `POST /api/cns`
- `GET /api/skills`
- `POST /api/skills`
- `POST /api/skills/checkin`
- `GET /api/coach?period=day&anchor_date=YYYY-MM-DD`

## Важные замечания по формулам

В проекте есть прозрачная стартовая реализация рейтингов. Это не медицинская оценка и не медицинская рекомендация. Цели сна и питания настраиваются в `.env`/позже в настройках профиля. Веса общего рейтинга соответствуют ТЗ: сон 25%, питание 25%, тренировки 20%, скиллы 15%, ЦНС 15%; мягкая коррекция ЦНС ограничена ±5.

Пока нет персональных целей и фактических логов, рейтинги не подменяются фиктивными значениями. Пустой модуль показывает «Нет данных».

## Следующие этапы

- P0: полноценный food database/распознавание продуктов, детальный drill-down, персональные цели, расширение правил регулярности.
- P1: календарь с месячными агрегатами и брифингами.
- P2: корреляции, периодический коуч, интеграция быстрых логов с часов.
