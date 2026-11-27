# Rental Housing API

Back-end for a housing rental platform in Germany: listings, search and filtering,
bookings, reviews, JWT authentication with tenant / landlord roles.

Includes **RosaRent** — a small pink website (plain HTML/CSS/JS in `frontend/`) on top of the API.

**Stack:** Django 5.2 · Django REST Framework · SimpleJWT · MySQL 8 · Docker · AWS EC2

## Project structure

```
config/            Django settings, root urls, wsgi
apps/
  urls.py          main API router — every app is connected here
  common/          shared base errors, exception handler, seed_demo command
  users/           custom user (login by email), roles, JWT auth
  listings/        listings CRUD, status, search, filters, ordering, pagination
  bookings/        bookings, overlap check, confirm / reject / cancel
  reviews/         reviews and ratings, one per ended stay
  analytics/       search history, listing views, popular searches and listings
frontend/          RosaRent website: index.html, css/, js/ (ES modules, no build step)
```

Every app follows the same layered layout:

| Package        | Responsibility                                                   |
|----------------|------------------------------------------------------------------|
| `choices/`     | enum classes (`TextChoices`)                                     |
| `constants/`   | static values                                                    |
| `dto/`         | DRF serializers: input validation and output format              |
| `filters/`     | search / filter conditions and ordering                          |
| `paginators/`  | pagination classes                                               |
| `errors/`      | domain errors with HTTP status and error code                    |
| `models/`      | database models                                                  |
| `repositories/`| database queries only                                            |
| `services/`    | business logic                                                   |
| `controllers/` | HTTP layer: request → DTO → service → response                   |
| `permissions/` | DRF permission classes                                           |
| `tests/`       | API tests                                                        |

## Deployment

Production on AWS EC2 (Nginx + Gunicorn + MySQL in Docker): see [DEPLOY.md](DEPLOY.md).

## Run with Docker (MySQL)

```bash
cp .env.example .env   # then fill in SECRET_KEY and passwords
docker compose up -d --build
```

- Website: http://localhost:8080/ (Nginx, same as in production)
- API: http://localhost:8000/api/ (or http://localhost:8080/api/ through Nginx)
- Swagger: http://localhost:8000/api/docs/

Create an admin user:

```bash
docker compose exec web python manage.py createsuperuser
```

## Demo data

```bash
docker compose exec web python manage.py seed_demo          # create
docker compose exec web python manage.py seed_demo --reset  # recreate
```

Creates 3 landlords, 4 tenants, 20 listings in 8 German cities, bookings in every status,
reviews, views and search history. The data is the same on every run (fixed random seed).

| Role     | Accounts                                                     |
|----------|--------------------------------------------------------------|
| landlord | `katrin@demo.example.com`, `thomas@…`, `aylin@…`             |
| tenant   | `anna@demo.example.com`, `lukas@…`, `sofia@…`, `jonas@…`     |

Password for all demo accounts: `DemoPass-2026` (change with `--password` or `DEMO_PASSWORD` in `.env`).
Demo accounts are for local presentations only — do not seed a public server with the default password.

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

### Listings — `/api/listings/`

| Method       | Path            | Access              | Description                              |
|--------------|-----------------|---------------------|------------------------------------------|
| GET          | ``              | anyone              | search active listings (see parameters)  |
| POST         | ``              | landlord            | create listing                           |
| GET          | `my/`           | landlord            | own listings, including inactive         |
| GET          | `{id}/`         | anyone / owner      | inactive listing is visible only to owner|
| PUT / PATCH  | `{id}/`         | owner               | full / partial update                    |
| DELETE       | `{id}/`         | owner               | delete                                   |
| PATCH        | `{id}/status/`  | owner               | `{"is_active": false}` hide / show       |

Search parameters (all optional, can be combined):

| Parameter                 | Example                               | Meaning                                  |
|---------------------------|---------------------------------------|------------------------------------------|
| `search`                  | `search=balcony`                      | keywords in title or description         |
| `location`                | `location=Kreuzberg`                  | city, district or postal code prefix     |
| `price_min`, `price_max`  | `price_min=50&price_max=120`          | price per night, EUR                     |
| `rooms_min`, `rooms_max`  | `rooms_min=2.5`                       | number of rooms (half rooms allowed)     |
| `property_type`           | `property_type=room&property_type=studio` | one or several types: `apartment`, `house`, `studio`, `room`, `loft` |
| `ordering`                | `ordering=-views_count`               | `price`, `-price`, `created_at`, `-created_at` (default), `-views_count`, `-reviews_count` |
| `page`, `page_size`       | `page=2&page_size=20`                 | pagination, max page size 50             |

### Bookings — `/api/bookings/`

| Method | Path              | Access            | Description                                        |
|--------|-------------------|-------------------|----------------------------------------------------|
| POST   | ``                | tenant            | `{"listing_id", "check_in", "check_out"}` → `pending` |
| GET    | ``                | tenant            | own bookings, `?scope=active\|completed\|cancelled` |
| GET    | `requests/`       | landlord          | bookings of own listings, `?status=pending`, `?listing_id=` |
| GET    | `{id}/`           | tenant or owner   | booking details                                    |
| POST   | `{id}/confirm/`   | listing owner     | `pending` → `confirmed`                            |
| POST   | `{id}/reject/`    | listing owner     | `pending` → `rejected`                             |
| POST   | `{id}/cancel/`    | tenant            | `pending` / `confirmed` → `cancelled`              |

Business rules:

- check-in not in the past, at most 365 days ahead, stay 1–90 nights;
- `pending` and `confirmed` bookings block the dates; the check-out day is free for the next guest;
- parallel requests for the same dates are serialized with a row lock (`SELECT ... FOR UPDATE`) —
  only one of them can succeed;
- price per night is copied into the booking, later price changes do not affect it;
- a `pending` booking can be cancelled until check-in, a `confirmed` one until 2 days before check-in;
- a booking is *completed* when it is `confirmed` and the check-out date has passed (derived, not stored).

### Reviews

| Method | Path                         | Access   | Description                                         |
|--------|------------------------------|----------|-----------------------------------------------------|
| GET    | `/api/listings/{id}/reviews/`| anyone   | reviews + `average_rating`, `reviews_count`; `?ordering=-created_at\|created_at\|-rating\|rating` |
| POST   | `/api/listings/{id}/reviews/`| tenant   | `{"rating": 1-5, "text"}`                           |
| PATCH  | `/api/reviews/{id}/`         | author   | change rating or text                               |
| DELETE | `/api/reviews/{id}/`         | author   | delete review                                       |

Rules: a review needs a `confirmed` booking of this listing whose check-out date has come;
every review is linked to one booking (unique), so one stay = one review.

Every listing in responses has `views_count`, `reviews_count` and `average_rating`.

### Analytics — `/api/analytics/`

| Method | Path                 | Access        | Description                                               |
|--------|----------------------|---------------|-----------------------------------------------------------|
| GET    | `searches/popular/`  | anyone        | most frequent keywords, `?days=30&limit=10`               |
| GET    | `searches/my/`       | authenticated | own search history grouped by keyword, `?limit=10`        |
| DELETE | `searches/my/`       | authenticated | clear own search history                                  |
| GET    | `listings/popular/`  | anyone        | active listings with most views in the period, `?days=30&limit=10` |

What is recorded:

- **search history** — every listing search with a non-empty `search` keyword (normalized: lower case,
  single spaces); only the first page, so paging does not count the same search twice;
- **views** — every opening of a listing's detail page; the owner's own views are not counted.

## Errors

All errors use one format; `details` is present for validation errors:

```json
{"error": {"code": "validation_error", "message": "Invalid data.",
           "details": {"price_min": ["price_min cannot be greater than price_max."]}}}
```

| Status | When                                              |
|--------|---------------------------------------------------|
| 400    | invalid data or query parameters                  |
| 401    | no or invalid token                               |
| 403    | wrong role, not the owner / author, no ended stay for a review |
| 404    | object not found or hidden                        |
| 409    | conflict: email taken, dates booked, wrong status change, deadline passed |
