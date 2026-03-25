# Open House App — Phase 1: Backend Core

**Project:** Zula Open House Event App (standalone, NOT part of Iris)
**Stack:** Flask + raw sqlite3 + Gunicorn (no SQLAlchemy, no ORM)
**Reference Design:** `OPENHOUSE_APP_DESIGN.md` in Claude project memory

This is a brand new project. There is no existing codebase. You are building from scratch.

---

## ⛔ COMPLETION GATE — Read This First

This task is not complete until EVERY item below is implemented, tested, and verified.

1. ☐ `server/db.py` exists and exposes `get_db()`, `init_db()`, `close_db()` functions. `get_db()` returns a connection with `row_factory = sqlite3.Row` and WAL mode enabled.
2. ☐ `server/schema.sql` exists and creates all 5 tables (`guests`, `demo_stations`, `interest_categories`, `interest_selections`, `queue_entries`) with all columns, constraints, CHECK clauses, and indexes exactly as specified in the design doc schema.
3. ☐ `server/seed.py` exists and seeds 7 interest categories and at least 4 demo stations. Running it twice does not create duplicates (INSERT OR IGNORE or equivalent).
4. ☐ `server/app.py` exists and creates a Flask app with: CORS enabled, JSON error handlers (400, 404, 409, 422, 500) returning the standard error shape with `request_id`, blueprint registration for all route files, `teardown_appcontext` for DB cleanup, and a `GET /api/health` endpoint returning `{"status": "ok"}`.
5. ☐ `server/middleware.py` exists and provides a `require_admin_pin` decorator that reads `X-Admin-Pin` header, compares against `ADMIN_PIN` env var, and returns 401 with standard error shape on mismatch. Missing header also returns 401.
6. ☐ `server/routes/registration.py` exists with: `POST /api/register` (full validation, creates Guest + InterestSelections + QueueEntries in one transaction, returns 201), `GET /api/interests` (returns interest categories with `has_demo` and `demo_station_id`), `GET /api/queue/status/<guest_id>` (returns queue positions with `position_in_queue` among WAITING entries and estimated wait).
7. ☐ `server/routes/admin_stations.py` exists with: `GET /api/admin/stations` (list with queue depths and current_demo), `POST /api/admin/stations` (create), `PUT /api/admin/stations/<id>` (update), `DELETE /api/admin/stations/<id>` (delete, 409 if active queue entries exist).
8. ☐ `server/routes/admin_interests.py` exists with: `GET /api/admin/interests` (list with linked station info), `POST /api/admin/interests` (create), `PUT /api/admin/interests/<id>` (update), `DELETE /api/admin/interests/<id>` (delete, retain orphaned selections, return warning if selections exist).
9. ☐ `server/routes/admin_guests.py` exists with: `GET /api/admin/guests?search=` (search by name/email), `POST /api/admin/guests` (manual registration, same logic as public register), `PUT /api/admin/guests/<id>` (edit guest record, partial update, re-validate email uniqueness), `POST /api/admin/guests/<id>/add-to-queue` (add to station queue, 409 if already queued).
10. ☐ `server/routes/admin_queue.py` exists with: `GET /api/admin/queue/<station_id>` (ordered queue list), `POST /api/admin/queue/<station_id>/next` (advance_queue algorithm — complete current IN_DEMO + cascade + call next WAITING), `POST /api/admin/queue/entry/<entry_id>/status` (manual transitions: CALLED→IN_DEMO with cascade, CALLED→NO_SHOW, WAITING→NO_SHOW).
11. ☐ `server/routes/admin_export.py` exists with: `GET /api/admin/stats` (summary statistics), `GET /api/admin/export` (CSV download with columns: first_name, last_name, email, phone, email_consent, referral_source, registered_at, interests, demos_completed, demos_not_completed).
12. ☐ All admin route files apply `@require_admin_pin` to every endpoint.
13. ☐ The `advance_queue` function implements the EXACT algorithm from the design doc: (a) check for CALLED guest → 409 if found, (b) auto-complete IN_DEMO guest → cascade ON_HOLD→WAITING if no other IN_DEMO entries, (c) call next WAITING by lowest position.
14. ☐ The IN_DEMO cascade correctly holds all other WAITING entries for the same guest when transitioning CALLED→IN_DEMO.
15. ☐ The COMPLETED cascade correctly releases all ON_HOLD entries for the same guest back to WAITING — but ONLY if the guest has no other IN_DEMO entries at other stations.
16. ☐ `requirements.txt` exists with Flask, flask-cors, gunicorn, pytest.
17. ☐ `run.py` exists at project root and starts the Flask app on port 8002 in debug mode.
18. ☐ `server/tests/conftest.py` exists and provides: `app` fixture (Flask app with in-memory SQLite + schema initialized), `client` fixture (test client), `admin_headers` fixture (dict with valid X-Admin-Pin header), and `seed_data` fixture (creates test interest categories and demo stations).
19. ☐ `server/tests/test_registration.py` exists with at least 12 tests covering: successful registration with interests, duplicate email 409, field validation (missing required fields, invalid email, invalid phone, invalid referral_source, email_consent=false rejection), interest selection creates QueueEntries for demo stations only, position assignment is sequential per station.
20. ☐ `server/tests/test_queue.py` exists with at least 15 tests covering: advance_queue happy path (no current demo), advance_queue with auto-complete, CALLED→IN_DEMO with ON_HOLD cascade, COMPLETED cascade releases ON_HOLD (only when no other IN_DEMO), "Next" blocked when guest is CALLED (409), "Next" skips ON_HOLD entries, position preservation after ON_HOLD round-trip, empty queue returns both fields null, invalid status transitions return 422, NO_SHOW from CALLED, NO_SHOW from WAITING, COMPLETED is NOT an allowed manual transition.
21. ☐ `server/tests/test_admin_crud.py` exists with at least 10 tests covering: station CRUD, interest CRUD (including delete with existing selections), guest search, guest edit with email uniqueness, manual guest registration, add-to-queue (including 409 for duplicate), CSV export columns, stats endpoint, PIN auth rejection (missing and wrong PIN).
22. ☐ Full test suite passes: `python3 -m pytest server/tests/ -v` — output pasted in completion report.
23. ☐ Server starts cleanly: `python3 run.py` launches without errors, `curl http://localhost:8002/api/health` returns `{"status": "ok"}`.

If any of items 1–23 are not done, you are not done.

---

## Project Structure

Create this directory structure at the path Lee specifies (he'll tell you where to put it):

```
zula-openhouse/
├── run.py
├── requirements.txt
├── .env.example
├── server/
│   ├── __init__.py
│   ├── app.py
│   ├── db.py
│   ├── schema.sql
│   ├── seed.py
│   ├── middleware.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── registration.py
│   │   ├── admin_stations.py
│   │   ├── admin_interests.py
│   │   ├── admin_guests.py
│   │   ├── admin_queue.py
│   │   └── admin_export.py
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_registration.py
│       ├── test_queue.py
│       └── test_admin_crud.py
```

---

## TASK 1: Project Scaffolding + Database Layer

### 1A: Project Initialization

**`requirements.txt`:**
```
flask>=3.0
flask-cors>=4.0
gunicorn>=21.0
pytest>=8.0
python-dotenv>=1.0
```

**`.env.example`:**
```
ADMIN_PIN=1234
DATABASE_PATH=openhouse.db
FLASK_ENV=development
```

**`run.py`:**
```python
import os
from dotenv import load_dotenv
load_dotenv()
from server.app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8002, debug=True)
```

### 1B: Database Helper Module

**`server/db.py`** — Thin wrapper around raw sqlite3. No ORM.

Required functions:

- `get_db()` — Returns the current request's database connection. Stored on Flask `g` object. Connection settings: `row_factory = sqlite3.Row`, `PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`. If connection already exists on `g`, return it.
- `init_db(app)` — Takes the Flask app, reads `schema.sql`, executes it against a new connection. Called once at app startup. Database path comes from `app.config['DATABASE_PATH']` (defaults to env var `DATABASE_PATH`, fallback `openhouse.db`).
- `close_db(e=None)` — Closes the connection stored on `g` if it exists. Registered as `teardown_appcontext`.

Important: This is raw sqlite3, NOT SQLAlchemy. Do not import or reference SQLAlchemy anywhere in this project.

### 1C: Schema

**`server/schema.sql`** — Exact schema from the design doc:

```sql
CREATE TABLE IF NOT EXISTS guests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    email_consent BOOLEAN NOT NULL DEFAULT 0,
    referral_source TEXT,
    registered_at DATETIME NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS demo_stations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    estimated_demo_minutes INTEGER NOT NULL DEFAULT 15,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    display_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS interest_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL UNIQUE,
    description TEXT,
    display_order INTEGER NOT NULL DEFAULT 0,
    station_id INTEGER,
    FOREIGN KEY (station_id) REFERENCES demo_stations(id)
);

CREATE TABLE IF NOT EXISTS interest_selections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    interest_id INTEGER NOT NULL,
    has_demo BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (guest_id) REFERENCES guests(id),
    FOREIGN KEY (interest_id) REFERENCES interest_categories(id),
    UNIQUE(guest_id, interest_id)
);

CREATE TABLE IF NOT EXISTS queue_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    station_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'WAITING'
        CHECK(status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD', 'COMPLETED', 'NO_SHOW')),
    position INTEGER NOT NULL,
    created_at DATETIME NOT NULL DEFAULT (datetime('now')),
    called_at DATETIME,
    completed_at DATETIME,
    FOREIGN KEY (guest_id) REFERENCES guests(id),
    FOREIGN KEY (station_id) REFERENCES demo_stations(id),
    UNIQUE(guest_id, station_id)
);

CREATE INDEX IF NOT EXISTS idx_queue_station_status ON queue_entries(station_id, status, position);
CREATE INDEX IF NOT EXISTS idx_queue_guest_status ON queue_entries(guest_id, status);
CREATE INDEX IF NOT EXISTS idx_guests_email ON guests(email);
```

Note: The design doc had an `interest_category` TEXT field on `demo_stations`. We've dropped that — the relationship goes the other direction: `interest_categories.station_id` → `demo_stations.id`. This is cleaner and matches the design doc's D-07 decision rationale.

### 1D: Seed Data

**`server/seed.py`** — Idempotent seed script. Must be runnable via `python3 -m server.seed` from the project root OR callable as `seed_db(db)` from app startup.

Seed demo stations first (because interest_categories references them via FK):

```python
DEMO_STATIONS = [
    ("TED Hair Restoration", "Alma TED for non-invasive hair restoration", 20, 1),
    ("Anti-Aging & Skin Rejuvenation", "Opus & Harmony for fine lines and wrinkles", 15, 2),
    ("Body Contouring", "Accent Prime body sculpting", 15, 3),
    ("HydraFacial", "Deep clean, hydrate, glow", 15, 4),
    ("Injectables Consultation", "Botox, fillers, and facial balancing with Dr. Todd", 10, 5),
]
# Columns: (name, description, estimated_demo_minutes, display_order)

INTEREST_CATEGORIES = [
    ("Hair Restoration", "Restore thicker, healthier hair", 1, "TED Hair Restoration"),
    ("Anti-Aging & Skin Rejuvenation", "Turn back the clock on fine lines and wrinkles", 2, "Anti-Aging & Skin Rejuvenation"),
    ("Acne & Scarring", "Clear skin, fade scars", 3, None),
    ("Body Contouring", "Sculpt and tone without surgery", 4, "Body Contouring"),
    ("Injectables", "Botox, fillers, and facial balancing", 5, "Injectables Consultation"),
    ("HydraFacial & Spa Services", "Deep clean, hydrate, glow", 6, "HydraFacial"),
    ("Laser Hair Removal", "Smooth skin, no razors", 7, None),
]
# Columns: (label, description, display_order, linked_station_name_or_None)
```

For each interest category, look up the station_id by name if a linked station is provided. Use `INSERT OR IGNORE` to ensure idempotency.

### 1E: Flask App Factory

**`server/app.py`** — `create_app(test_config=None)` function.

Requirements:
- Accept optional `test_config` dict to override settings (used by test fixtures)
- Load `DATABASE_PATH` from env var (default: `openhouse.db`)
- If `test_config` is provided, override config with it (this is how tests pass `DATABASE_PATH=':memory:'`)
- Enable CORS (allow all origins — this is a one-day event app)
- Register `close_db` as `teardown_appcontext`
- Initialize DB (`init_db`) on first request or at startup
- Register all route blueprints
- Register JSON error handlers for 400, 404, 409, 422, 500 — all return:
  ```json
  {
    "error": {
      "code": "ERROR_CODE",
      "message": "Human-readable message",
      "request_id": "uuid4"
    }
  }
  ```
- Add `GET /api/health` endpoint returning `{"status": "ok"}`

### 1F: PIN Middleware

**`server/middleware.py`** — `require_admin_pin` decorator.

```python
import functools
import os
from flask import request, jsonify
import uuid

def require_admin_pin(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        pin = request.headers.get('X-Admin-Pin')
        expected = os.environ.get('ADMIN_PIN', '1234')
        if not pin or pin != expected:
            return jsonify({
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Invalid or missing admin PIN.",
                    "request_id": str(uuid.uuid4())
                }
            }), 401
        return f(*args, **kwargs)
    return decorated
```

---

## TASK 2: Registration + CRUD Endpoints

All endpoints in this task are straightforward CRUD. Implement every one — do not skip any.

### 2A: Registration Routes

**File: `server/routes/registration.py`**
**Blueprint prefix:** `/api`

#### POST /api/register

**Purpose:** Public guest registration.

**Request body (JSON):**
```json
{
  "first_name": "string — required, 1-50 chars, alpha + spaces/hyphens/apostrophes",
  "last_name": "string — required, 1-50 chars, alpha + spaces/hyphens/apostrophes",
  "email": "string — required, 5-254 chars, pattern: ^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$",
  "phone": "string — optional, digits only after stripping, 10-15 chars",
  "email_consent": "boolean — required, MUST be true",
  "referral_source": "string — optional, must be one of: Friend/Family, Social Media, Google, Drove By, I'm a Zula Client, Other",
  "interest_ids": "array of integer — optional, each must be a valid interest_category ID"
}
```

**Validation rules (implement ALL):**
- `first_name`: required, 1-50 chars, strip whitespace, reject if empty after strip
- `last_name`: required, 1-50 chars, strip whitespace, reject if empty after strip
- `email`: required, 5-254 chars, must match `^[^@\s]+@[^@\s]+\.[^@\s]+$`, case-insensitive uniqueness check (store lowercase)
- `phone`: optional, strip all non-digit chars, if provided must be 10-15 digits
- `email_consent`: required, must be `true` (boolean). If `false` or missing, return 422 with message "Email consent is required to register."
- `referral_source`: optional, if provided must be in the allowed list. Invalid values return 422.
- `interest_ids`: optional, each ID must reference an existing interest_category. Invalid IDs return 422.

**Transaction logic (single transaction):**
1. Insert guest record
2. For each `interest_id` in `interest_ids`:
   a. Look up the interest_category to get `station_id` (may be NULL)
   b. Insert into `interest_selections` with `has_demo = (station_id IS NOT NULL AND station is active)`
   c. If `has_demo` is true, insert into `queue_entries` with `status='WAITING'` and `position = MAX(position) + 1` for that station (use `COALESCE(MAX(position), 0) + 1`)
3. Commit

**Response 201:**
```json
{
  "guest": {
    "id": 42,
    "first_name": "Jane",
    "last_name": "Smith",
    "registered_at": "2026-04-25T14:30:00"
  },
  "queue_entries": [
    {
      "station_name": "TED Hair Restoration",
      "position": 7,
      "estimated_wait_minutes": 120
    }
  ],
  "interests": ["Hair Restoration", "Anti-Aging & Skin Rejuvenation", "Injectables"],
  "raffle_entered": true
}
```

Estimated wait calculation: `(position_in_waiting_queue - 1) * estimated_demo_minutes` where `position_in_waiting_queue` is the guest's rank among WAITING entries at that station.

**Response 409:** Email already registered. Code: `DUPLICATE_EMAIL`. Message: `"This email is already registered. Please check in with a staff member if you need to update your selections."`

**Response 422:** Validation error. Code: `VALIDATION_ERROR`. Include field-level detail in `details` object.

#### GET /api/interests

**Purpose:** Return interest categories for the guest tile screen.

**No authentication.**

**Response 200:**
```json
{
  "interests": [
    {
      "id": 1,
      "label": "Hair Restoration",
      "description": "Restore thicker, healthier hair",
      "has_demo": true,
      "demo_station_id": 3,
      "display_order": 1
    }
  ]
}
```

`has_demo` is true when `station_id IS NOT NULL` AND the linked station's `is_active = 1`.

#### GET /api/queue/status/<guest_id>

**Purpose:** Guest checks their queue positions (confirmation screen polling).

**No authentication.**

**Response 200:**
```json
{
  "guest_name": "Jane Smith",
  "queue_entries": [
    {
      "station_name": "TED Hair Restoration",
      "status": "WAITING",
      "position_in_queue": 3,
      "estimated_wait_minutes": 40
    }
  ]
}
```

`position_in_queue`: Count of WAITING entries at this station with a lower `position` value than this guest's entry, plus 1. This is the guest's rank among WAITING entries, NOT their raw position value.

`estimated_wait_minutes`: `(position_in_queue - 1) * estimated_demo_minutes`. Null for ON_HOLD entries.

**Response 404:** Guest not found.

### 2B: Admin Station Routes

**File: `server/routes/admin_stations.py`**
**Blueprint prefix:** `/api/admin`
**Every endpoint:** `@require_admin_pin`

#### GET /api/admin/stations

**Response 200:**
```json
{
  "stations": [
    {
      "id": 3,
      "name": "TED Hair Restoration",
      "description": "Alma TED for non-invasive hair restoration",
      "is_active": true,
      "estimated_demo_minutes": 20,
      "display_order": 1,
      "queue_depth": 5,
      "current_demo": {
        "guest_name": "John Doe",
        "entry_id": 98,
        "started_at": "2026-04-25T14:15:00"
      }
    }
  ]
}
```

`queue_depth`: Count of entries with `status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')` for this station.
`current_demo`: The IN_DEMO entry, or null if none.

#### POST /api/admin/stations

**Request:**
```json
{
  "name": "string — required, 1-100 chars, unique",
  "description": "string — optional",
  "estimated_demo_minutes": "integer — required, 5-60",
  "is_active": "boolean — optional, default true",
  "display_order": "integer — optional, defaults to MAX(display_order)+1"
}
```

**Response 201:** The created station object.
**Response 409:** Name already exists.

#### PUT /api/admin/stations/<station_id>

**Request:** Partial update — only provided fields are changed. Same validation as POST for any field provided.

**Response 200:** The updated station object.
**Response 404:** Station not found.

#### DELETE /api/admin/stations/<station_id>

Only allowed if station has no queue entries with `status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')`. If active entries exist, return 409 with message: `"Cannot delete station with active queue entries. Complete or remove all entries first."`

Also unlink any interest_categories that reference this station (set their `station_id = NULL`).

**Response 200:** `{"deleted": true}`
**Response 404:** Station not found.
**Response 409:** Active queue entries exist.

### 2C: Admin Interest Routes

**File: `server/routes/admin_interests.py`**
**Blueprint prefix:** `/api/admin`
**Every endpoint:** `@require_admin_pin`

#### GET /api/admin/interests

**Response 200:**
```json
{
  "interests": [
    {
      "id": 1,
      "label": "Hair Restoration",
      "description": "Restore thicker, healthier hair",
      "display_order": 1,
      "station": {
        "id": 3,
        "name": "TED Hair Restoration"
      }
    },
    {
      "id": 2,
      "label": "Acne & Scarring",
      "description": "Clear skin, fade scars",
      "display_order": 3,
      "station": null
    }
  ]
}
```

#### POST /api/admin/interests

**Request:**
```json
{
  "label": "string — required, 1-100 chars, unique",
  "description": "string — optional, 0-200 chars",
  "display_order": "integer — optional, defaults to MAX(display_order)+1",
  "station_id": "integer — optional, FK to demo_stations — validate exists if provided"
}
```

**Response 201:** The created interest object (with station info if linked).
**Response 409:** Label already exists.
**Response 422:** station_id references a non-existent station.

#### PUT /api/admin/interests/<interest_id>

Partial update. If `station_id` is provided, validate it exists. If `station_id` is explicitly `null`, unlink from station.

**Response 200:** Updated interest object.
**Response 404:** Interest not found.

#### DELETE /api/admin/interests/<interest_id>

If guests have selected this interest (rows exist in `interest_selections` for this `interest_id`), the `interest_selections` rows are RETAINED (for CSV export data integrity) but the interest_category row is deleted.

**Response 200:**
```json
{
  "deleted": true,
  "warning": "3 guest selections for this interest were retained for export purposes."
}
```

The `warning` field is only present if orphaned selections exist. If no selections reference this interest, `warning` is omitted.

**Response 404:** Interest not found.

### 2D: Admin Guest Management Routes

**File: `server/routes/admin_guests.py`**
**Blueprint prefix:** `/api/admin`
**Every endpoint:** `@require_admin_pin`

#### GET /api/admin/guests

**Query param:** `?search=jane` — searches `first_name`, `last_name`, and `email` using SQL LIKE `%query%` (case-insensitive). If no search param, return all guests.

**Response 200:**
```json
{
  "guests": [
    {
      "id": 42,
      "first_name": "Jane",
      "last_name": "Smith",
      "email": "jane@gmail.com",
      "phone": "2565551234",
      "referral_source": "Social Media",
      "registered_at": "2026-04-25T14:30:00",
      "interest_count": 3,
      "demos_completed": 1,
      "demos_pending": 2
    }
  ]
}
```

`interest_count`: COUNT of interest_selections for this guest.
`demos_completed`: COUNT of queue_entries with status='COMPLETED'.
`demos_pending`: COUNT of queue_entries with status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD').

#### POST /api/admin/guests

**Purpose:** Manual guest registration by staff. Identical validation and transaction logic as `POST /api/register`. Same request body, same response shape, same 409 for duplicate email.

Reuse the registration logic — extract it into a shared helper function (e.g., `register_guest(data, db)`) that both endpoints call.

#### PUT /api/admin/guests/<guest_id>

**Request:** Partial update. Only provided fields are updated.
```json
{
  "first_name": "string — optional, 1-50 chars",
  "last_name": "string — optional, 1-50 chars",
  "email": "string — optional, valid email, re-check uniqueness",
  "phone": "string — optional"
}
```

If `email` is being changed, check that the new email doesn't belong to a different guest. If it does, return 409 with code `DUPLICATE_EMAIL`.

**Response 200:** Updated guest object.
**Response 404:** Guest not found.
**Response 409:** Email belongs to another guest.

#### POST /api/admin/guests/<guest_id>/add-to-queue

**Request:**
```json
{
  "station_id": "integer — required, must reference existing active demo station"
}
```

Creates a new QueueEntry for this guest at this station with `status='WAITING'` and the next available position. Also creates an InterestSelection if one doesn't exist for the linked interest_category.

**Response 201:**
```json
{
  "queue_entry": {
    "entry_id": 201,
    "station_name": "HydraFacial",
    "position": 12,
    "estimated_wait_minutes": 45
  }
}
```

**Response 404:** Guest or station not found.
**Response 409:** Guest is already in queue for this station. Message: `"Guest is already queued for this station."`

### 2E: Admin Export & Stats Routes

**File: `server/routes/admin_export.py`**
**Blueprint prefix:** `/api/admin`
**Every endpoint:** `@require_admin_pin`

#### GET /api/admin/stats

**Response 200:**
```json
{
  "total_registrations": 142,
  "total_demos_completed": 87,
  "registrations_by_interest": {
    "Hair Restoration": 45,
    "Anti-Aging & Skin Rejuvenation": 62
  },
  "registrations_by_referral": {
    "Social Media": 40,
    "Friend/Family": 55,
    "Google": 20,
    "I'm a Zula Client": 12,
    "Other": 15
  },
  "queue_depths": {
    "TED Hair Restoration": 5,
    "HydraFacial": 3
  }
}
```

`registrations_by_interest`: COUNT of interest_selections grouped by interest category label. Use a LEFT JOIN to interest_categories to get the label — if the category was deleted, use the interest_id as a fallback (or skip orphans).

`queue_depths`: COUNT of active queue entries (status IN WAITING, CALLED, IN_DEMO, ON_HOLD) grouped by station name.

#### GET /api/admin/export

**Response:** CSV file download.

**Headers:**
```
Content-Type: text/csv
Content-Disposition: attachment; filename=openhouse_guests_YYYY-MM-DD.csv
```

**Columns:** `first_name`, `last_name`, `email`, `phone`, `email_consent`, `referral_source`, `registered_at`, `interests`, `demos_completed`, `demos_not_completed`

- `interests`: Comma-separated list of interest category labels the guest selected
- `demos_completed`: Comma-separated list of station names where the guest's status is COMPLETED
- `demos_not_completed`: Comma-separated list of station names where the guest's status is NOT COMPLETED (WAITING, CALLED, IN_DEMO, ON_HOLD, NO_SHOW)

Use Python's `csv` module with `io.StringIO`. Return as a Flask `Response` with the correct headers.

---

## TASK 3: Queue Algorithm

This is the core logic of the app. The queue algorithm lives in `server/routes/admin_queue.py` but the cascade logic should be extracted into helper functions at the top of the file (or in a separate `server/queue_logic.py` module — your call, but keep the helpers testable).

### 3A: Queue View Endpoint

#### GET /api/admin/queue/<station_id>

**Response 200:**
```json
{
  "station": {
    "id": 3,
    "name": "TED Hair Restoration",
    "estimated_demo_minutes": 20
  },
  "current_demo": {
    "entry_id": 98,
    "guest_name": "John Doe",
    "started_at": "2026-04-25T14:15:00",
    "elapsed_minutes": 12
  },
  "called": {
    "entry_id": 101,
    "guest_name": "Jane Smith",
    "called_at": "2026-04-25T14:27:00"
  },
  "queue": [
    {
      "entry_id": 102,
      "guest_name": "Bob Lee",
      "status": "WAITING",
      "position": 3,
      "waited_minutes": 25
    },
    {
      "entry_id": 105,
      "guest_name": "Alice Park",
      "status": "ON_HOLD",
      "position": 4,
      "reason": "Currently in demo at HydraFacial"
    }
  ]
}
```

- `current_demo`: The entry with status=IN_DEMO at this station, or null.
- `called`: The entry with status=CALLED at this station, or null.
- `queue`: All entries with status IN (WAITING, ON_HOLD), ordered by `position ASC`.
- `waited_minutes`: Minutes since `created_at`. Use `(julianday('now') - julianday(created_at)) * 1440`.
- `reason` for ON_HOLD: Look up which station the guest is currently IN_DEMO at. Format: `"Currently in demo at {station_name}"`.

**Response 404:** Station not found.

### 3B: Advance Queue (The Core Algorithm)

#### POST /api/admin/queue/<station_id>/next

**The algorithm (implement EXACTLY):**

```
Step 1: GUARD — Check for CALLED guest
    Query: SELECT from queue_entries WHERE station_id=? AND status='CALLED'
    If found → return 409 with guest name:
        "Jane Smith has been called but hasn't started their demo yet.
         Start their demo or mark as No Show first."

Step 2: AUTO-COMPLETE — Complete current IN_DEMO guest (if any)
    Query: SELECT from queue_entries WHERE station_id=? AND status='IN_DEMO'
    If found:
        a. UPDATE status='COMPLETED', completed_at=datetime('now')
        b. CASCADE RELEASE: Check if this guest has any OTHER IN_DEMO entries
           Query: SELECT COUNT(*) FROM queue_entries
                  WHERE guest_id=? AND status='IN_DEMO' AND id != ?
           If count == 0:
               UPDATE all ON_HOLD entries for this guest → status='WAITING'
               Record which stations were released (for response)

Step 3: CALL NEXT — Find lowest-position WAITING entry
    Query: SELECT from queue_entries
           WHERE station_id=? AND status='WAITING'
           ORDER BY position ASC LIMIT 1
    If found:
        UPDATE status='CALLED', called_at=datetime('now')

Step 4: COMMIT — All of the above in a single transaction

Step 5: RETURN
```

**Response 200:**
```json
{
  "completed": {
    "entry_id": 98,
    "guest_name": "John Doe",
    "cascade_released": [
      {"station_name": "HydraFacial", "status": "WAITING"}
    ]
  },
  "called": {
    "entry_id": 101,
    "guest_name": "Jane Smith",
    "position": 7
  }
}
```

`completed` is null if no one was IN_DEMO.
`called` is null if no one is WAITING.
If both are null: `{"completed": null, "called": null, "message": "Queue is empty."}`

**Response 409:** Guest is CALLED but not yet IN_DEMO (Step 1 guard).
**Response 404:** Station not found.

### 3C: Manual Status Transitions

#### POST /api/admin/queue/entry/<entry_id>/status

**Request:**
```json
{
  "new_status": "IN_DEMO | NO_SHOW"
}
```

**Allowed transitions:**

| Current Status | new_status | Effect |
|---|---|---|
| CALLED | IN_DEMO | Start demo. CASCADE: All other WAITING entries for this guest → ON_HOLD. |
| CALLED | NO_SHOW | Mark no-show. No cascade. |
| WAITING | NO_SHOW | Remove from queue. No cascade. |

**Any other transition → 422** with message: `"Invalid transition from {current} to {new_status}."` In particular: COMPLETED is NEVER an allowed manual transition. It only happens through the /next endpoint.

**Response 200 (IN_DEMO transition):**
```json
{
  "entry": {
    "entry_id": 101,
    "status": "IN_DEMO",
    "guest_name": "Jane Smith"
  },
  "cascade_effects": [
    {
      "entry_id": 105,
      "station_name": "HydraFacial",
      "new_status": "ON_HOLD"
    }
  ]
}
```

**Response 200 (NO_SHOW transition):**
```json
{
  "entry": {
    "entry_id": 101,
    "status": "NO_SHOW",
    "guest_name": "Jane Smith"
  },
  "cascade_effects": []
}
```

**ON_HOLD cascade (CALLED → IN_DEMO):**
```sql
UPDATE queue_entries
SET status = 'ON_HOLD'
WHERE guest_id = ? AND id != ? AND status = 'WAITING'
```

---

## TASK 4: Test Suite

**Framework:** pytest
**Database:** In-memory SQLite (`:memory:`) — NEVER touch a file-based database in tests.
**Location:** `server/tests/`

### 4A: Test Fixtures

**`server/tests/conftest.py`:**

```python
import pytest
import os
from server.app import create_app
from server.db import get_db, init_db

@pytest.fixture
def app():
    """Create app with in-memory test database."""
    os.environ['ADMIN_PIN'] = 'test-pin-1234'
    app = create_app(test_config={
        'DATABASE_PATH': ':memory:',
        'TESTING': True,
    })
    with app.app_context():
        init_db(app)
        # Seed test data
        db = get_db()
        _seed_test_data(db)
        db.commit()
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def admin_headers():
    return {'X-Admin-Pin': 'test-pin-1234', 'Content-Type': 'application/json'}

def _seed_test_data(db):
    """Seed minimal test data: 2 demo stations, 3 interest categories."""
    db.execute("""
        INSERT INTO demo_stations (name, description, estimated_demo_minutes, is_active, display_order)
        VALUES ('Station Alpha', 'Test station A', 15, 1, 1)
    """)
    db.execute("""
        INSERT INTO demo_stations (name, description, estimated_demo_minutes, is_active, display_order)
        VALUES ('Station Beta', 'Test station B', 10, 1, 2)
    """)
    db.execute("""
        INSERT INTO demo_stations (name, description, estimated_demo_minutes, is_active, display_order)
        VALUES ('Station Inactive', 'Inactive station', 15, 0, 3)
    """)
    # Interest categories: 2 with demo stations, 1 without
    db.execute("""
        INSERT INTO interest_categories (label, description, display_order, station_id)
        VALUES ('Interest A', 'Has demo at Alpha', 1, 1)
    """)
    db.execute("""
        INSERT INTO interest_categories (label, description, display_order, station_id)
        VALUES ('Interest B', 'Has demo at Beta', 2, 2)
    """)
    db.execute("""
        INSERT INTO interest_categories (label, description, display_order, station_id)
        VALUES ('Interest C', 'No demo', 3, NULL)
    """)
```

### 4B: Registration Tests

**File: `server/tests/test_registration.py`**

Minimum 12 tests. Each test is a function named `test_*`. Required tests:

1. `test_register_success` — Valid registration with 2 demo interests and 1 non-demo interest. Verify: 201, guest returned, 2 queue_entries created, 3 interests returned, `raffle_entered=true`.
2. `test_register_no_interests` — Valid registration with no interests selected. Verify: 201, empty queue_entries, empty interests.
3. `test_register_duplicate_email` — Register twice with same email. Verify: first returns 201, second returns 409 with code `DUPLICATE_EMAIL`.
4. `test_register_missing_first_name` — Omit first_name. Verify: 422.
5. `test_register_missing_email` — Omit email. Verify: 422.
6. `test_register_invalid_email_format` — Send `email: "notanemail"`. Verify: 422.
7. `test_register_invalid_phone` — Send `phone: "abc"`. Verify: 422.
8. `test_register_email_consent_false` — Send `email_consent: false`. Verify: 422 with message about consent being required.
9. `test_register_email_consent_missing` — Omit email_consent. Verify: 422.
10. `test_register_invalid_referral_source` — Send `referral_source: "TikTok"`. Verify: 422.
11. `test_register_invalid_interest_id` — Send `interest_ids: [999]`. Verify: 422.
12. `test_register_position_sequential` — Register 3 guests all selecting the same demo interest. Verify positions are 1, 2, 3 at that station.
13. `test_register_inactive_station_no_queue` — Select an interest linked to an inactive station. Verify: InterestSelection created with `has_demo=false`, no QueueEntry created.
14. `test_interests_endpoint` — GET /api/interests. Verify: returns all categories, has_demo is correct (true for active-station-linked, false for unlinked and inactive-station-linked), display_order is respected.
15. `test_queue_status_endpoint` — Register a guest, then GET /api/queue/status/<id>. Verify: correct guest name, queue entries with positions and estimated wait.

### 4C: Queue Algorithm Tests

**File: `server/tests/test_queue.py`**

Minimum 15 tests. These are the most critical tests in the app.

Helper: Write a `register_guest(client, interests=None)` helper that POSTs to /api/register with valid data and returns the response JSON. This avoids repeating registration boilerplate in every test.

Required tests:

1. `test_advance_empty_queue` — Call /next on a station with no entries. Verify: 200, both `completed` and `called` are null.
2. `test_advance_calls_first_waiting` — Register 2 guests for Station Alpha. Call /next. Verify: `completed` is null, `called` is the first guest (lowest position).
3. `test_advance_completes_in_demo_and_calls_next` — Register 2 guests. Call /next (calls guest 1). Start demo on guest 1 (POST status=IN_DEMO). Call /next again. Verify: `completed` is guest 1 (status=COMPLETED), `called` is guest 2.
4. `test_advance_blocked_when_called` — Register 1 guest. Call /next (guest is CALLED). Call /next again. Verify: 409 with code `GUEST_ALREADY_CALLED`.
5. `test_in_demo_cascade_holds_other_queues` — Register 1 guest for both Station Alpha and Station Beta. Call /next at Alpha (guest called). Start demo at Alpha (guest → IN_DEMO). Verify: guest's Station Beta entry is now ON_HOLD.
6. `test_complete_cascade_releases_held` — Continue from test 5 setup. Call /next at Alpha again (auto-completes guest). Verify: guest's Station Beta entry is back to WAITING.
7. `test_advance_skips_on_hold` — Register guest A for Alpha and Beta. Register guest B for Alpha. Start demo for guest A at Beta (so A is ON_HOLD at Alpha). Call /next at Alpha. Verify: guest B is called (guest A skipped because ON_HOLD).
8. `test_position_preserved_after_hold_roundtrip` — Register guest A (position 1) and guest B (position 2) for Alpha. Put guest A on hold (via IN_DEMO at Beta). Complete A's demo at Beta. Verify: A is back to WAITING at Alpha with original position 1, still ahead of B.
9. `test_no_show_from_called` — Call /next (guest is CALLED). POST status=NO_SHOW. Verify: status is NO_SHOW.
10. `test_no_show_from_waiting` — Register a guest. POST status=NO_SHOW on their WAITING entry. Verify: status is NO_SHOW.
11. `test_completed_not_manual` — Register a guest, advance to CALLED. Try POST status=COMPLETED. Verify: 422. COMPLETED is never a valid manual transition.
12. `test_invalid_transition_waiting_to_in_demo` — Try to go directly from WAITING to IN_DEMO. Verify: 422.
13. `test_cascade_only_when_no_other_in_demo` — Register guest for Alpha, Beta, and a third station. Start demo at Alpha (Beta and third go ON_HOLD). Start demo at Beta somehow (this would require /next at Beta calling them, which isn't possible if they're ON_HOLD — so actually: register guest for 3 stations, call /next at Alpha and Beta simultaneously before starting either demo, then start demo at Alpha). Actually, simplify: Register guest for Alpha and Beta. /next at Alpha → guest CALLED at Alpha. Start demo at Alpha → guest IN_DEMO at Alpha, Beta → ON_HOLD. Now call /next at Alpha to complete Alpha's demo → since no other IN_DEMO, Beta → WAITING.
14. `test_queue_view_endpoint` — Register 3 guests, advance some through states. GET /api/admin/queue/<station_id>. Verify: response has correct station info, current_demo, called, and ordered queue list.
15. `test_estimated_wait_calculation` — Register 3 guests for a station with 15-min estimated demos. GET queue status. Verify: guest 1 wait = 0, guest 2 wait = 15, guest 3 wait = 30.

### 4D: Admin CRUD Tests

**File: `server/tests/test_admin_crud.py`**

Minimum 10 tests.

1. `test_pin_auth_missing` — Call any admin endpoint without X-Admin-Pin header. Verify: 401.
2. `test_pin_auth_wrong` — Call any admin endpoint with wrong PIN. Verify: 401.
3. `test_station_crud_lifecycle` — Create station → list stations (verify it appears) → update name → verify update → delete → verify gone. Full lifecycle.
4. `test_station_delete_blocked_with_active_entries` — Create station, register a guest for it, try to delete. Verify: 409.
5. `test_interest_crud_lifecycle` — Create interest → list interests → update label → verify → delete → verify gone.
6. `test_interest_delete_retains_selections` — Create interest, register a guest who selects it, delete the interest. Verify: interest gone from list, but guest's selection is retained (can be verified via CSV export or direct DB check).
7. `test_guest_search` — Register 3 guests. Search by partial first name. Verify: correct results returned. Search by email. Verify: correct result.
8. `test_guest_edit` — Register a guest, then PUT to update their email. Verify: email changed. Then try to PUT a different guest's email to one that's taken. Verify: 409.
9. `test_manual_registration` — POST to /api/admin/guests with the same shape as public register. Verify: 201, same DB state as public registration.
10. `test_add_to_queue` — Register a guest with Interest A only. Then POST /api/admin/guests/<id>/add-to-queue for Station Beta. Verify: 201, new queue entry created. Try again for same station. Verify: 409.
11. `test_csv_export` — Register 2 guests, complete one demo. GET /api/admin/export. Verify: response is CSV, has correct headers, correct number of rows, demos_completed and demos_not_completed columns are populated correctly.
12. `test_stats_endpoint` — Register 3 guests with various interests and referral sources. GET /api/admin/stats. Verify: total_registrations, registrations_by_interest counts, registrations_by_referral counts.

---

## Server Start & Verify Protocol

After all implementation is complete:

```bash
# 1. Install dependencies
cd /path/to/zula-openhouse
pip3 install -r requirements.txt --break-system-packages

# 2. Run full test suite — paste complete output
python3 -m pytest server/tests/ -v

# 3. Start server
python3 run.py

# 4. Verify health
curl -s http://localhost:8002/api/health
# Expected: {"status": "ok"}

# 5. Verify seed data loaded
curl -s http://localhost:8002/api/interests | python3 -m json.tool
# Expected: 7 interest categories, some with has_demo=true

# 6. Verify admin auth
curl -s -H "X-Admin-Pin: 1234" http://localhost:8002/api/admin/stations | python3 -m json.tool
# Expected: 5 stations with queue_depth 0

# 7. Verify admin auth rejection
curl -s http://localhost:8002/api/admin/stations
# Expected: 401 error
```

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate at the top of this document. For each item 1–23:

1. Confirm the file exists on disk
2. Confirm the specified behavior is implemented (not just imported/referenced)
3. For every import in any file, confirm the imported module exists on disk
4. Run `python3 -m pytest server/tests/ -v` and paste the COMPLETE output
5. If anything is missing, implement it now before declaring done

The test suite passing is ONE line item (item 22). Items 1–21 and 23 must also be verified independently.
