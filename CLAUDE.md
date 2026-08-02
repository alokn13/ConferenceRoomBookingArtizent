# Conference Room Booking System

## Project Overview
A Flask REST API for reserving corporate conference rooms. It manages rooms,
employees (organizers), and time-bound bookings, and prevents double-booking by
detecting scheduling conflicts on a per-room basis. Intended consumers are
internal clients/front-ends that create, reschedule, cancel, and query room
reservations over JSON/HTTP.

## Tech Stack
- Language: Python 3.14 (venv built with 3.14.6)
- Framework: Flask 3.0
- ORM: Flask-SQLAlchemy 3.1 (SQLAlchemy 2.0)
- Database: SQLite (`db/bookings.db`)
- Testing: pytest 8 + pytest-cov (no tests written yet; `tests/` is scaffolded)

## Architecture
- `app.py` — application factory (`create_app`) plus a module-level `app` for
  `flask run`. Owns config, the shared `db` instance, blueprint registration,
  `db.create_all()`, and the `/health` endpoint.
- `models.py` — SQLAlchemy models: `ConferenceRoom`, `Employee`, `Booking`.
- `routes/` — one Blueprint per resource (`bookings_bp`, `rooms_bp`).
- `utils/conflict.py` — `check_overlap()`, the single source of truth for
  booking conflict detection.
- `db/seed_data.py` — drops, recreates, and seeds sample data.

### Data model
- `Booking` links a `room_id` (→ `conference_rooms`) and `organizer_id`
  (→ `employees`), a `start_time`/`end_time`, and a `status`.
- `status` is `'scheduled'` by default; cancellation is a **soft delete** that
  sets `status = 'cancelled'` (rows are never physically removed).

### API endpoints
- `GET  /health`
- `GET  /rooms`, `GET /rooms/<id>`, `GET /rooms/<id>/availability?date=YYYY-MM-DD`
- `GET  /bookings?room_id=&organizer_id=`, `GET /bookings/<id>`
- `POST /bookings`, `PUT /bookings/<id>` (reschedule), `DELETE /bookings/<id>` (cancel)

## Coding Conventions
1. **Uniform response envelope.** Every endpoint returns
   `{'data': ..., 'error': ..., 'status': <int>}`. On success `error` is `None`;
   on failure `data` is `None` and a message is set. For non-200 responses,
   return a `(body, status_code)` tuple so the HTTP status matches the envelope's
   `status` field.
2. **Models own their serialization.** Never hand-build response dicts from a
   model; add/extend a `to_dict()` on the model and use it.
3. **One Blueprint per resource** in `routes/`, named `<resource>_bp` and
   registered in `create_app`. Import the shared `db` from `app`, not a new instance.
4. **Datetimes are ISO 8601, parsed via `datetime.fromisoformat`.** Wrap parsing
   in `try/except ValueError` and return a 400 on bad input. Values are stored as
   naive `DateTime` — do not mix in timezone-aware datetimes.
5. **Validation order in write endpoints:** presence of required fields → datetime
   parse → `end > start` → `check_overlap`. Preserve this order when adding fields.
6. **Conflict logic lives only in `utils/conflict.py`.** Do not reimplement
   overlap checks inline in routes; call `check_overlap`.

## Do Not Touch
- **Secrets & credentials.** Never create, edit, or commit `.env` or any file
  containing API keys, passwords, or connection strings. `.env.example` is the
  only committed env template. (`.env` is git-ignored.) The hardcoded
  `SECRET_KEY` in `app.py` is a workshop placeholder — do not treat it as a real
  secret or extend the pattern.
- **`check_overlap` semantics.** The strict `<` / `>` comparisons are
  deliberate: back-to-back bookings (e.g. `09:00–09:30` then `09:30–10:00`) must
  stay allowed, and only `status == 'scheduled'` bookings block a slot. Do not
  loosen these without a clear reason and test coverage.
- **`db/bookings.db`.** Generated artifact, git-ignored. Do not commit it or edit
  it by hand; recreate it via the seed script.

## Useful Context
- **Setup & run** (from project root, venv activated):
  ```
  pip install -r requirements.txt
  python db/seed_data.py          # drops + recreates + seeds the DB
  flask run                       # FLASK_APP=app.py; serves on 127.0.0.1:5000
  ```
- **Seeding is destructive:** `seed_data.py` calls `db.drop_all()` before
  reseeding (5 rooms, 10 employees, 20 bookings). Do not run it against data you
  want to keep.
- **Known edge cases in `check_overlap` to keep in mind when extending:**
  - `if exclude_id:` skips exclusion when the id is `0` (falsy). Prefer
    `is not None` if IDs could ever be 0 (SQLite autoincrement starts at 1, so
    it's latent, not active).
  - `room_id` from JSON is not type-coerced; a string `room_id` can silently miss
    the filter and let a conflict through.
  - Check-then-insert is not atomic — no DB-level uniqueness guards against a race
    between the overlap check and commit.
