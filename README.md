# API Key Access Manager

Система управління API-ключами та доступом до сервісів на Python/FastAPI.

## Що реалізовано

- JWT-автентифікація користувачів.
- Ролі: `admin`, `developer`, `auditor`.
- Управління сервісами: `billing`, `reports` або будь-які власні сервіси.
- Управління scopes/permissions для кожного сервісу.
- Створення API-ключів для конкретного сервісу і набору scopes.
- API-ключ показується тільки один раз при створенні.
- У базі зберігається не ключ, а HMAC-SHA256 hash + короткий prefix.
- Перевірка доступу за `X-API-Key` або `Authorization: ApiKey <key>`.
- Revoke і rotate API-ключів.
- Fixed-window rate limit на кожен API-ключ.
- Audit log для логінів, створення сервісів, створення/використання/відкликання ключів і denied access.
- SQLite за замовчуванням, але `DATABASE_URL` можна замінити на PostgreSQL-compatible URL.
- Тести для основних security flow.

## Архітектура

```text
app/
  api/
    dependencies.py        FastAPI dependencies: DB session, JWT user, API-key guard
    routers/               HTTP endpoints
  core/
    config.py              ENV-конфігурація
    exceptions.py          Domain exceptions + HTTP mapping
    security.py            Password hashing, JWT, API-key hashing
  db/
    session.py             SQLAlchemy engine/session/Base
    base.py                Model registry for table creation
  models/                  SQLAlchemy ORM models
  schemas/                 Pydantic request/response DTO
  services/                Бізнес-логіка без HTTP-шару
  cli.py                   init-db, seed, create-admin
tests/                     pytest integration tests
```

Потік перевірки ключа:

```text
Client -> X-API-Key -> /access/check
  -> hash_api_key()
  -> lookup ApiKey.hashed_key
  -> status/expires/service/scopes checks
  -> rate limit check
  -> audit log
  -> allowed response
```

## Швидкий запуск

```bash
cd /Users/vitaliy/Documents/Codex/2026-06-05/c-api/outputs/api-key-access-manager
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m app.cli init-db
python -m app.cli seed
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Після запуску:

- API: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

Seed створює:

- Admin: `admin@example.com` / `Admin12345!`
- Developer: `developer@example.com` / `Developer12345!`
- Services: `billing`, `reports`
- Scopes: `read:billing`, `write:billing`, `read:reports`, `export:reports`

## Запуск тестів

```bash
cd /Users/vitaliy/Documents/Codex/2026-06-05/c-api/outputs/api-key-access-manager
source .venv/bin/activate
pytest -q
```

Або:

```bash
make test
```

## Команди CLI

Створити таблиці:

```bash
python -m app.cli init-db
```

Заповнити демо-даними:

```bash
python -m app.cli seed
```

Створити адміністратора вручну:

```bash
python -m app.cli create-admin --email owner@example.com --password 'StrongPassword123!' --full-name 'Owner'
```

## Приклад через curl

Логін адміністратора:

```bash
curl -s -X POST http://127.0.0.1:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"Admin12345!"}'
```

Збережіть `access_token` з відповіді:

```bash
export TOKEN='PASTE_ACCESS_TOKEN_HERE'
```

Подивитися сервіси та scopes:

```bash
curl -s http://127.0.0.1:8000/services \
  -H "Authorization: Bearer $TOKEN"
```

Збережіть `id` сервісу `billing` та `id` scope `read:billing`, потім створіть API-ключ:

```bash
curl -s -X POST http://127.0.0.1:8000/api-keys \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Production billing reader",
    "service_id": "PASTE_BILLING_SERVICE_ID",
    "scope_ids": ["PASTE_READ_BILLING_SCOPE_ID"],
    "rate_limit_per_minute": 60
  }'
```

Збережіть `plain_key` з відповіді. Він показується тільки один раз:

```bash
export API_KEY='PASTE_PLAIN_KEY_HERE'
```

Перевірити доступ:

```bash
curl -s -X POST http://127.0.0.1:8000/access/check \
  -H "X-API-Key: $API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"service_slug":"billing","required_scopes":["read:billing"]}'
```

Виклик demo endpoint, який вимагає `billing` + `read:billing`:

```bash
curl -s http://127.0.0.1:8000/demo/billing-reports \
  -H "X-API-Key: $API_KEY"
```

Відкликати ключ:

```bash
curl -s -X POST http://127.0.0.1:8000/api-keys/PASTE_API_KEY_ID/revoke \
  -H "Authorization: Bearer $TOKEN"
```

Rotate ключа:

```bash
curl -s -X POST http://127.0.0.1:8000/api-keys/PASTE_API_KEY_ID/rotate \
  -H "Authorization: Bearer $TOKEN"
```

Audit logs:

```bash
curl -s http://127.0.0.1:8000/audit-logs \
  -H "Authorization: Bearer $TOKEN"
```

## ENV

```bash
APP_NAME=API Key Access Manager
ENV=dev
DATABASE_URL=sqlite:///./api_keys.db
JWT_SECRET=change-this-jwt-secret-in-production
API_KEY_PEPPER=change-this-api-key-pepper-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=60
AUTO_CREATE_TABLES=true
```

Для production обов'язково змініть:

- `JWT_SECRET`
- `API_KEY_PEPPER`
- `DATABASE_URL`

## Основні endpoints

```text
GET  /health
POST /auth/bootstrap-admin
POST /auth/login
GET  /auth/me
POST /users
GET  /users
GET  /services
POST /services
POST /services/{service_id}/scopes
POST /api-keys
GET  /api-keys
POST /api-keys/{api_key_id}/revoke
POST /api-keys/{api_key_id}/rotate
POST /access/check
GET  /demo/billing-reports
GET  /audit-logs
```

