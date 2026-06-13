# LLM-консультации: Auth Service + Bot Service

[![Python](https://img.shields.io/badge/Python-000?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-000?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-000?style=for-the-badge&logo=docker&logoColor=white)](https://docs.docker.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-000?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-000?style=for-the-badge&logo=redis&logoColor=white)](https://redis.io/)
[![RabbitMQ](https://img.shields.io/badge/RabbitMQ-000?style=for-the-badge&logo=rabbitmq&logoColor=white)](https://www.rabbitmq.com/)
[![Celery](https://img.shields.io/badge/Celery-000?style=for-the-badge&logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![Telegram](https://img.shields.io/badge/Telegram-000?style=for-the-badge&logo=telegram&logoColor=white)](https://telegram.org/)
[![pytest](https://img.shields.io/badge/pytest-000?style=for-the-badge&logo=pytest&logoColor=white)](https://docs.pytest.org/)

Два независимых микросервиса для регистрации/авторизации пользователей и Telegram-бота с асинхронной обработкой LLM-запросов через Celery, RabbitMQ и Redis.

## Архитектура

```mermaid
flowchart TB
    User["Пользователь<br/>(Swagger / Telegram)"]

    subgraph auth["Auth Service"]
        Auth["FastAPI<br/>register · login · me"]
    end

    PG[(PostgreSQL)]

    subgraph bot["Bot Service"]
        Bot["Telegram bot<br/>/token · текст"]
    end

    Redis[(Redis)]

    RMQ[RabbitMQ]
    Worker["Celery Worker"]
    OR[OpenRouter API]

    User -->|"JWT access_token<br/>register / login / me"| Auth
    Auth --> PG

    User -->|"/token jwt"| Bot
    Bot <-->|"tg:access_token:&lt;user_id&gt;"| Redis

    Bot -->|send_task| RMQ
    RMQ --> Worker
    Worker --> OR
    Worker -->|"llm:result:*"| Redis
```

### Разделение ответственности

| Сервис | Ответственность | Чего нет в сервисе |
|--------|-----------------|-------------------|
| **Auth Service** | Регистрация, логин, refresh, выпуск JWT, `/auth/me` | Telegram, OpenRouter, Celery, RabbitMQ |
| **Bot Service** | Валидация JWT, Telegram-хэндлеры, публикация задач | Регистрация, логин, хранение пользователей, прямой доступ к БД Auth |

JWT создаётся **только** в Auth Service. Bot Service проверяет подпись и срок действия токена тем же `JWT__SECRET_KEY`.

## Сценарий работы

1. **Регистрация** в Auth Service (`POST /auth/register`) с email вида `surname@email.com` (например, `ivanov@email.com`) и паролем.
2. **Логин** (`POST /auth/login`) — получение `access_token` и `refresh_token`.
3. **Проверка профиля** (`GET /auth/me`) с заголовком `Authorization: Bearer <access_token>`.
4. В Telegram-боте: команда `/token <access_token>` — JWT сохраняется в Redis по ключу `tg:access_token:<telegram_user_id>`.
5. Текстовое сообщение боту — задача `llm_request` публикуется в RabbitMQ через Celery.
6. Celery worker вызывает OpenRouter, сохраняет результат в Redis (`llm:result:<chat_id>:<task_id>`) и отправляет ответ в Telegram.

## Стек

- **Auth Service:** FastAPI, SQLAlchemy (async), PostgreSQL, bcrypt, python-jose
- **Bot Service:** aiogram 3, Celery, RabbitMQ, Redis, OpenRouter (LangChain)
- **Инфраструктура:** Docker Compose, Alembic (migrations)

## Быстрый старт

### 1. Настройка окружения

```bash
cp .env.example .env
```

Заполните в `.env`:

- `JWT__SECRET_KEY` — общий секрет для обоих сервисов (≥ 32 символов)
- `BOT__TOKEN` — токен Telegram-бота от [@BotFather](https://t.me/BotFather)
- `OPENROUTER__API_KEY` — ключ [OpenRouter](https://openrouter.ai/)

### 2. Запуск через Docker Compose

```bash
docker compose up -d --build
```

| Сервис | URL / порт |
|--------|------------|
| Auth Service (Swagger/Scalar) | http://localhost:8000/docs |
| Bot Service (health) | http://localhost:8001/health |
| RabbitMQ Management | http://localhost:15672 (guest/guest) |
| PostgreSQL | localhost:5432 |

Контейнеры: `postgres`, `migrations`, `auth_service`, `rabbitmq`, `redis`, `bot_service`, `bot_telegram`, `celery_worker`.

### 3. Локальные тесты (без Docker)

Тесты не требуют PostgreSQL, Redis, RabbitMQ и Telegram — используются in-memory моки и `fakeredis`.

```bash
# Auth Service — 70 тестов
cd auth_service
uv run pytest

# Bot Service — 71 тест
cd bot_service
uv run pytest
```

## API Auth Service

| Метод | Endpoint | Описание |
|-------|----------|----------|
| POST | `/auth/register` | Регистрация (`email`, `password`) |
| POST | `/auth/login` | Логин (OAuth2 form: `username`=email, `password`) |
| POST | `/auth/refresh` | Обновление пары токенов |
| GET | `/auth/me` | Профиль текущего пользователя (Bearer JWT) |

JWT содержит claims: `sub` (UUID пользователя), `role`, `iat`, `exp`, `jti`.

## Bot Service: авторизация

- Команда `/start` — инструкция по авторизации
- Команда `/token <access_token>` — сохранение JWT в Redis
- Текстовое сообщение — постановка LLM-задачи в очередь (только при валидном токене)
- Без токена / с истёкшим / с невалидным JWT — отказ с понятным сообщением

## Асинхронная цепочка LLM

1. **Handler** (`app/bot/handlers.py`) — `enqueue_llm_request()`, без прямых вызовов OpenRouter
2. **Producer** (`app/tasks/producer.py`) — `celery_app.send_task("llm_request", ...)`
3. **RabbitMQ** — брокер сообщений Celery
4. **Celery Worker** (`app/tasks/llm_tasks.py`) — вызов OpenRouter, отправка ответа в Telegram
5. **Redis** — хранение JWT пользователя (`tg:access_token:*`) и результатов LLM (`llm:result:*`)

## Тесты

### Auth Service (`auth_service/tests/`)

| Каталог | Содержание |
|---------|------------|
| `unit/` | security (JWT, bcrypt), config, ORM-модели |
| `integration/` | register, login, me, refresh через ASGI + in-memory репозитории |
| `fakes.py` | In-memory User/RefreshToken репозитории (без PostgreSQL) |

### Bot Service (`bot_service/tests/`)

| Каталог | Содержание |
|---------|------------|
| `unit/` | JWT-валидация, config, OpenRouter payload |
| `mocks/` | Telegram-хэндлеры, Celery publish, fakeredis |
| `integration/` | Celery task `llm_request` с замоканным OpenRouter |

Используются: `pytest`, `pytest-asyncio`, `pytest-mock`, `fakeredis`, `httpx`.

## Скриншоты

### Auth Service — Swagger

**Регистрация пользователя**

![Регистрация](image/register.png)

**Логин и получение JWT**

![Логин](image/login.png)

**Профиль `/auth/me` по Bearer-токену**

![Профиль /auth/me](image/me.png)

### Telegram-бот

**Работа бота: авторизация и LLM-запрос**

![Работа Telegram-бота](image/work.png)

### RabbitMQ

**Management UI — очереди**

![RabbitMQ](image/rabbitmq.png)

**Connections — подключения worker и producer**

![RabbitMQ connections](image/rabbitmq-connections.png)

### Тестирование

**Auth Service — 70 passed**

![Auth Service tests](image/auth_tests.png)

**Bot Service — 71 passed**

![Bot Service tests](image/bot_tests.png)

## Структура репозитория

```
python_final/
├── auth_service/          # FastAPI: регистрация, JWT, refresh
├── bot_service/           # Telegram-бот, Celery tasks, OpenRouter
├── migrations/            # Alembic-миграции PostgreSQL
├── rabbitmq/              # Конфиг совместимости с RabbitMQ 4
├── image/                 # Скриншоты для отчёта
├── docker-compose.yaml
├── .env.example
└── README.md
```

## Соответствие критериям оценки

| Критерий | Реализация |
|----------|------------|
| Архитектура (2 сервиса) | Auth и Bot разделены, JWT только в Auth |
| Auth: register/login/JWT/me | Endpoints работают, пароль хешируется (bcrypt) |
| Bot: JWT-авторизация | Валидация подписи/exp, привязка к `telegram_user_id` через Redis |
| Celery + RabbitMQ + Redis | Асинхронная цепочка, Redis для JWT и результатов LLM |
| Тесты | 70 + 71 тест, unit + integration, моки без внешних сервисов |
| Документация и скриншоты | README, Swagger, Telegram, RabbitMQ, pytest |
| Email `surname@email.com` | Формат используется при регистрации (пример: `ivanov@email.com`) |
