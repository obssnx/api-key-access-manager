# Git workflow for project start

Цей файл описує логічний старт репозиторію: гілки, послідовність комітів, Pull Request / Merge Request title та описи.

## Branch strategy

Base branch:

```text
main
```

Initial feature branch:

```text
feature/init-api-key-access-manager
```

Recommended future branches:

```text
feature/<short-feature-name>
fix/<short-bug-name>
chore/<maintenance-name>
release/v0.1.0
hotfix/<production-issue>
```

Для старту проєкту достатньо trunk-based підходу: `main` + короткі feature/fix гілки через Pull Request.

## Initial git commands

```bash
git init
git checkout -b feature/init-api-key-access-manager
git add .
git commit -m "chore: initialize repository metadata"
```

Якщо хочете зробити ідеально логічну історію, краще комітити не все одним комітом, а по блоках нижче.

## Logical commit sequence

1. `chore: initialize FastAPI project scaffold`

   Files:

   ```text
   .gitignore
   .env.example
   Makefile
   requirements.txt
   pytest.ini
   app/__init__.py
   app/main.py
   ```

2. `feat(auth): add users, roles, password hashing and JWT`

   Files:

   ```text
   app/core/config.py
   app/core/security.py
   app/core/exceptions.py
   app/models/enums.py
   app/models/user.py
   app/schemas/auth.py
   app/services/auth.py
   app/api/dependencies.py
   app/api/routers/auth.py
   app/api/routers/users.py
   ```

3. `feat(catalog): add services and scopes management`

   Files:

   ```text
   app/models/service.py
   app/schemas/service.py
   app/services/catalog.py
   app/api/routers/services.py
   ```

4. `feat(api-keys): add secure key lifecycle and access checks`

   Files:

   ```text
   app/models/api_key.py
   app/schemas/api_key.py
   app/services/api_keys.py
   app/services/access.py
   app/services/rate_limiter.py
   app/api/routers/api_keys.py
   app/api/routers/access.py
   ```

5. `feat(audit): add audit log model and admin audit endpoint`

   Files:

   ```text
   app/models/audit.py
   app/schemas/audit.py
   app/services/audit.py
   app/api/routers/audit.py
   app/db/session.py
   app/db/base.py
   app/models/__init__.py
   ```

6. `chore(cli): add database initialization and seed commands`

   Files:

   ```text
   app/cli.py
   ```

7. `test: cover API key access, revocation and rate limits`

   Files:

   ```text
   tests/conftest.py
   tests/test_system.py
   ```

8. `docs: document setup, architecture and API usage`

   Files:

   ```text
   README.md
   GIT_WORKFLOW.md
   ```

## Pull Request

Title:

```text
Initialize API Key Access Manager FastAPI service
```

Description:

```markdown
## Summary

Bootstraps the API Key Access Manager as a new FastAPI service.

## Included

- JWT authentication with admin, developer and auditor roles.
- Service and scope catalog management.
- Secure API-key creation with one-time plain key display.
- HMAC-hashed API-key storage with prefix-based identification.
- API-key access checks by service and required scopes.
- Revoke and rotate flows for API keys.
- Fixed-window per-key rate limiting.
- Audit logs for authentication, key lifecycle and access-denied events.
- CLI commands for database initialization, demo seed data and admin creation.
- Integration tests for the main access-control flows.
- Setup, architecture and curl usage documentation.

## Security notes

- Plain API keys are never stored in the database.
- Passwords are stored with PBKDF2-SHA256 hashes.
- Production deployments must override JWT_SECRET and API_KEY_PEPPER.

## Testing

- `python -m compileall app tests`
- `pytest -q`

## Local run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m app.cli seed
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
```

## Merge Request

Title:

```text
Initialize API Key Access Manager service
```

Description:

```markdown
## What changed

This merge request adds the initial FastAPI implementation for managing API keys and service-level access.

## Main capabilities

- User authentication and role-based access.
- Service/scope catalog.
- Secure API-key lifecycle: create, list, revoke, rotate.
- API-key validation endpoint and protected demo endpoint.
- Rate limiting and audit logging.
- CLI setup commands and test coverage.

## Validation

- All integration tests pass.
- Health endpoint returns `{"status":"ok","environment":"dev"}`.
```

## Squash merge title and body

Title:

```text
Initialize API Key Access Manager service
```

Body:

```markdown
Create the initial FastAPI service for API-key and service-access management.

Includes authentication, roles, service/scope catalog, secure API-key lifecycle,
access checks, audit logs, rate limiting, CLI setup commands, tests and README.
```

## Regular merge commit title and body

Title:

```text
Merge pull request #1 from feature/init-api-key-access-manager
```

Body:

```markdown
Initialize API Key Access Manager FastAPI service.

Adds the first production-ready project baseline with secure API-key handling,
role-based access, service scopes, audit logging, rate limiting and tests.
```

