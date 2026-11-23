# Rental Housing API

Back-end for a housing rental platform in Germany: listings, search and filtering,
bookings, reviews, JWT authentication with tenant / landlord roles.

**Stack:** Django 5.2 · Django REST Framework · SimpleJWT · MySQL 8 · Docker · AWS EC2

## Project structure

```
config/            Django settings, root urls, wsgi
apps/
  urls.py          main API router — every app is connected here
  common/          shared base errors and the exception handler
  users/           custom user (login by email), roles, JWT auth
```

Every app follows the same layered layout:

| Package        | Responsibility                                                   |
|----------------|------------------------------------------------------------------|
| `choices/`     | enum classes (`TextChoices`)                                     |
| `constants/`   | static values                                                    |
| `dto/`         | DRF serializers: input validation and output format              |
| `errors/`      | domain errors with HTTP status and error code                    |
| `models/`      | database models                                                  |
| `repositories/`| database queries only                                            |
| `services/`    | business logic                                                   |
| `controllers/` | HTTP layer: request → DTO → service → response                   |
| `permissions/` | DRF permission classes                                           |
| `tests/`       | API tests                                                        |

## Run with Docker (MySQL)

```bash
cp .env.example .env   # then fill in SECRET_KEY and passwords
docker compose up -d --build
```

- API: http://localhost:8000/api/
- Swagger: http://localhost:8000/api/docs/

Create an admin user:

```bash
docker compose exec web python manage.py createsuperuser
```

## Run locally without Docker (SQLite)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set DB_ENGINE=sqlite
python manage.py migrate
python manage.py runserver
```

## Tests

```bash
DB_ENGINE=sqlite python manage.py test apps
```

## API

### Auth — `/api/auth/`

| Method | Path         | Access        | Description                          |
|--------|--------------|---------------|--------------------------------------|
| POST   | `register/`  | anyone        | create account (name, email, password, role) |
| POST   | `login/`     | anyone        | get `access` + `refresh` JWT         |
| POST   | `refresh/`   | anyone        | new access token by refresh token    |
| POST   | `logout/`    | authenticated | blacklist the refresh token          |
| GET    | `me/`        | authenticated | current user                         |

Errors are returned in one format:

```json
{"error": {"code": "email_exists", "message": "A user with this email already exists."}}
```
