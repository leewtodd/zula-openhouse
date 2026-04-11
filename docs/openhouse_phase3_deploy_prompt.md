# Open House App — Phase 3: Deployment to Fly.io

## Project Context

- **Project root:** `/Users/leetodd/Desktop/Projects/zula-openhouse/`
- **Backend:** Flask 3.x, raw sqlite3, Gunicorn
- **Frontend:** React 18, Vite 5, Tailwind 3
- **Database:** SQLite with WAL mode, persistent volume on Fly.io
- **Production URL:** `welcome.zulamodernmedspa.com`
- **Dev commands:**
  - Backend: `python3 run.py` (from project root)
  - Frontend: `cd client && npm run dev -- --host` (from project root)
  - Tests: `python3 -m pytest server/tests/ -v` (from project root)
- **Admin PIN:** Set via `ADMIN_PIN` env var (default: `9852`)

## Project-Specific Gotchas

| Gotcha | Correct | CC Will Do Instead |
|--------|---------|-------------------|
| Python executable on macOS | `python3` (always) | `python` |
| Database is raw sqlite3 | `get_db()` returns sqlite3 connection with `Row` factory | Assume SQLAlchemy |
| `init_db()` takes NO arguments | Reads from Flask `current_app` context | Pass `app` as argument |
| `seed_db(db)` takes a db connection | Call within app context after `get_db()` | Call with no args or pass app |
| Vite build output | `client/dist/` | `client/build/` or `server/static/` |
| SQLite concurrent writes | Single Gunicorn worker required | Multiple workers (causes locking) |
| Flask app creation | `create_app()` factory function | Direct `app` module attribute |
| Port convention | 8080 for Fly.io internal | 8001, 5000, 8000 |
| Fly.io region | `atl` (closest to Huntsville AL) | `iad` or other |

## Known CC Deviations from Phases 1/2

These are already implemented differently from the original design doc. Do NOT change them — work with what exists:

1. `init_db()` takes no arguments — reads from `current_app` context
2. `seed_db(db)` takes a database connection — call within app context after `get_db()`
3. `create_app()` is the entry point — there is no module-level `app` variable
4. Vite builds to `client/dist/`, not `server/static/`

---

## ⛔ COMPLETION GATE — Read This First

This task is not complete until EVERY item below is implemented, tested, and verified.

1. ☐ `Dockerfile` — Multi-stage build: Node 18 builds frontend, Python 3.11-slim runs backend. Built frontend copied from `client/dist/` to `server/static/`. Single Gunicorn worker. Port 8080.
2. ☐ `fly.toml` — App name `zula-openhouse`, region `atl`, internal port 8080, persistent volume mounted at `/data`, health check on `/api/health`, ADMIN_PIN env var set.
3. ☐ `wsgi.py` exists at project root — creates the Flask app via `create_app()` for Gunicorn entry point.
4. ☐ `server/app.py` — SPA fallback: serves `server/static/index.html` for any non-API route. Serves static files from `server/static/`. Only active when `server/static/index.html` exists (doesn't break dev mode).
5. ☐ `server/app.py` — `DATABASE_PATH` defaults to `/data/openhouse.db` when `FLASK_ENV=production` (uses the persistent volume). Falls back to `openhouse.db` for local dev.
6. ☐ `manage.py` exists at project root — Flask CLI commands: `reset-db` (drops all data, re-inits schema, re-seeds — requires `--confirm` flag), `guest-count` (prints total registered guests), `backup-db` (copies db file to `/data/backup-YYYY-MM-DD-HHMMSS.db`).
7. ☐ `DEPLOY.md` exists at project root — Complete runbook covering: Fly.io app creation, volume creation, secrets, first deploy, DNS setup for `welcome.zulamodernmedspa.com`, QR code generation, subsequent deploys, SSH access, database backup, rollback procedure.
8. ☐ [E] `npm run build` succeeds — paste output.
9. ☐ [E] All existing tests pass: `python3 -m pytest server/tests/ -v` — paste full output.
10. ☐ [E] Docker build succeeds locally: `docker build -t zula-openhouse .` — paste final output lines.
11. ☐ [E] Health check works in Docker: `docker run -p 8080:8080 -e ADMIN_PIN=9852 zula-openhouse` then `curl http://localhost:8080/api/health` returns `{"status":"ok"}` — paste curl output.

If any of items 1–11 are not done, you are not done.

---

⚠️ DO NOT ask clarifying questions. DO NOT create discovery or exploration phases. The spec is complete. Start building with Task 1 immediately.

---

## TASK 1: Fix Dockerfile

The existing `Dockerfile` has several issues. Replace it entirely with:

### Requirements

- **Stage 1 (builder):** Node 18 Alpine. Install deps, copy client source, run `npm run build`. The build output goes to `client/dist/`.
- **Stage 2 (runtime):** Python 3.11-slim.
  - Copy `server/` directory
  - Copy `requirements.txt`, `wsgi.py`, `manage.py`, `run.py`
  - Copy built frontend from Stage 1: `COPY --from=builder /app/client/dist ./server/static/`
  - `pip install --no-cache-dir -r requirements.txt`
  - Expose port 8080
  - CMD: `gunicorn --bind 0.0.0.0:8080 --workers 1 --timeout 120 wsgi:app`

**Critical details:**
- **Single worker.** SQLite cannot handle concurrent writes. Multiple workers will cause `database is locked` errors.
- **No `--preload`.** The app factory pattern needs each worker to create its own app instance.
- The Gunicorn entry point is `wsgi:app`, referencing the new `wsgi.py` file.

---

## TASK 2: Create `wsgi.py`

Create `wsgi.py` at the project root:

```python
"""WSGI entry point for Gunicorn."""
from server.app import create_app

app = create_app()
```

That's it. Gunicorn imports `wsgi:app` which calls the factory.

---

## TASK 3: Update `fly.toml`

Replace the existing `fly.toml` with:

```toml
app = "zula-openhouse"
primary_region = "atl"

[build]

[env]
  FLASK_ENV = "production"
  ADMIN_PIN = "9852"
  DATABASE_PATH = "/data/openhouse.db"

[http_service]
  internal_port = 8080
  force_https = true
  auto_stop_machines = false
  auto_start_machines = true
  min_machines_running = 1

[[vm]]
  size = "shared-cpu-1x"
  memory = "256mb"

[mounts]
  source = "openhouse_data"
  destination = "/data"

[checks]
  [checks.health]
    type = "http"
    port = 8080
    path = "/api/health"
    interval = "30s"
    timeout = "5s"
```

**Key decisions:**
- `atl` region (Atlanta) — closest Fly.io region to Huntsville
- `auto_stop_machines = false` + `min_machines_running = 1` — app stays warm, no cold start on event day
- 256MB memory is plenty for SQLite + Flask serving <300 guests
- Persistent volume `openhouse_data` at `/data` for SQLite database
- `ADMIN_PIN` in env (not secrets — it's not sensitive enough to warrant secrets management for a one-day event app)

---

## TASK 4: Add SPA Fallback to `server/app.py`

The React app uses client-side routing (`/admin`, `/queue`). When a user navigates directly to `/admin`, Flask needs to serve `index.html` instead of returning 404.

Add the following to `create_app()`, AFTER all blueprint registrations:

```python
import os
from flask import send_from_directory

# SPA fallback — serve React frontend in production
static_dir = os.path.join(os.path.dirname(__file__), 'static')
if os.path.exists(os.path.join(static_dir, 'index.html')):
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_spa(path):
        # Serve static files if they exist (JS, CSS, images)
        file_path = os.path.join(static_dir, path)
        if path and os.path.exists(file_path) and os.path.isfile(file_path):
            return send_from_directory(static_dir, path)
        # Otherwise serve index.html for client-side routing
        return send_from_directory(static_dir, 'index.html')
```

**Critical:** This catch-all route MUST be registered AFTER all API blueprint routes. Flask matches routes in registration order. API routes (`/api/*`) are registered via blueprints first, so they take priority. The SPA catch-all only fires for non-API paths.

**Critical:** Only register the SPA route if `server/static/index.html` exists. This prevents breaking local dev mode where Vite serves the frontend.

Also update the database path default for production. In `create_app()`, update the config line:

```python
# BEFORE:
app.config['DATABASE_PATH'] = os.getenv('DATABASE_PATH', 'openhouse.db')

# AFTER:
default_db = '/data/openhouse.db' if os.getenv('FLASK_ENV') == 'production' else 'openhouse.db'
app.config['DATABASE_PATH'] = os.getenv('DATABASE_PATH', default_db)
```

---

## TASK 5: Create `manage.py`

Create `manage.py` at the project root with three CLI commands:

```python
"""Management CLI for Zula Open House."""
import os
import sys
import shutil
from datetime import datetime


def guest_count():
    """Print total registered guests."""
    from server.app import create_app
    app = create_app()
    with app.app_context():
        from server.db import get_db
        db = get_db()
        count = db.execute("SELECT COUNT(*) as cnt FROM guests").fetchone()['cnt']
        print(f"Total registered guests: {count}")


def reset_db():
    """Drop all data, re-init schema, re-seed. Requires --confirm flag."""
    if '--confirm' not in sys.argv:
        print("⚠️  This will DELETE ALL DATA. Run with --confirm to proceed.")
        sys.exit(1)

    from server.app import create_app
    app = create_app()
    with app.app_context():
        from server.db import get_db, init_db
        from server.seed import seed_db
        db = get_db()
        # Drop all tables
        tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        for table in tables:
            db.execute(f"DROP TABLE IF EXISTS {table['name']}")
        db.commit()
        # Re-init and re-seed
        init_db()
        db = get_db()
        seed_db(db)
        print("✅ Database reset and re-seeded.")


def backup_db():
    """Copy database to timestamped backup file."""
    from server.app import create_app
    app = create_app()
    db_path = app.config.get('DATABASE_PATH', 'openhouse.db')

    if not os.path.exists(db_path):
        print(f"❌ Database not found at {db_path}")
        sys.exit(1)

    backup_dir = os.path.dirname(db_path) or '.'
    timestamp = datetime.now().strftime('%Y-%m-%d-%H%M%S')
    backup_path = os.path.join(backup_dir, f"backup-{timestamp}.db")
    shutil.copy2(db_path, backup_path)
    print(f"✅ Backup created: {backup_path}")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 manage.py [guest-count|reset-db|backup-db]")
        sys.exit(1)

    command = sys.argv[1]
    if command == 'guest-count':
        guest_count()
    elif command == 'reset-db':
        reset_db()
    elif command == 'backup-db':
        backup_db()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
```

---

## TASK 6: Create `DEPLOY.md`

Create `DEPLOY.md` at the project root:

```markdown
# Zula Open House — Deployment Runbook

## Production URL
- **App:** https://welcome.zulamodernmedspa.com
- **Fly.io fallback:** https://zula-openhouse.fly.dev
- **Health check:** https://welcome.zulamodernmedspa.com/api/health

## First-Time Setup

### 1. Install Fly CLI
```bash
brew install flyctl
fly auth login
```

### 2. Create Fly.io App
```bash
cd /Users/leetodd/Desktop/Projects/zula-openhouse
fly apps create zula-openhouse
```

### 3. Create Persistent Volume (Atlanta region)
```bash
fly volumes create openhouse_data --region atl --size 1 --app zula-openhouse
```

### 4. Deploy
```bash
fly deploy --app zula-openhouse
```

### 5. Verify
```bash
fly status --app zula-openhouse
curl https://zula-openhouse.fly.dev/api/health
```

### 6. DNS Setup (GoDaddy)
Add these records for `welcome.zulamodernmedspa.com`:

First, get the IP addresses:
```bash
fly ips list --app zula-openhouse
```

Then add DNS records at GoDaddy:

| Type | Name | Value |
|------|------|-------|
| A | welcome | <IPv4 from fly ips list> |
| AAAA | welcome | <IPv6 from fly ips list> |

After DNS propagates (5-30 min):
```bash
fly certs add welcome.zulamodernmedspa.com --app zula-openhouse
```

Verify SSL:
```bash
fly certs show welcome.zulamodernmedspa.com --app zula-openhouse
```

### 7. Generate QR Code
Use any QR generator (e.g., qr-code-generator.com) with:
- URL: `https://welcome.zulamodernmedspa.com`
- Size: Large enough for print (300+ DPI)
- Save as PNG for signage

## Subsequent Deploys

```bash
cd /Users/leetodd/Desktop/Projects/zula-openhouse
git checkout main
fly deploy --app zula-openhouse
```

## Common Operations

### Check status
```bash
fly status --app zula-openhouse
```

### View logs
```bash
fly logs --app zula-openhouse
```

### SSH into container
```bash
fly ssh console --app zula-openhouse
```

### Guest count
```bash
fly ssh console --app zula-openhouse -C "python manage.py guest-count"
```

### Backup database
```bash
fly ssh console --app zula-openhouse -C "python manage.py backup-db"
```

### Reset database (DESTRUCTIVE)
```bash
fly ssh console --app zula-openhouse -C "python manage.py reset-db --confirm"
```

### Download database locally
```bash
fly ssh sftp get /data/openhouse.db ./openhouse-prod-backup.db --app zula-openhouse
```

## Rollback

```bash
fly releases --app zula-openhouse
# Find the last good release
fly deploy --image registry.fly.io/zula-openhouse:deployment-PREVIOUS_ID --app zula-openhouse
```

## Event Day Checklist

- [ ] Verify app is running: `curl https://welcome.zulamodernmedspa.com/api/health`
- [ ] Reset database to clean state: `fly ssh console -C "python manage.py reset-db --confirm" --app zula-openhouse`
- [ ] Verify seed data loaded: `fly ssh console -C "python manage.py guest-count" --app zula-openhouse` (should be 0)
- [ ] Test registration flow on phone
- [ ] Test admin login at `/admin` with PIN 9852
- [ ] Test queue board at `/queue`
- [ ] Print QR codes for signage
- [ ] Brief staff on PIN and queue workflow

## Architecture Notes

- **SQLite** on persistent volume — single-writer, perfect for <300 guests
- **Single Gunicorn worker** — required for SQLite (no concurrent write locking)
- **No external database** — everything is self-contained on the volume
- **Admin PIN** — set in fly.toml env vars, not Fly.io secrets
```

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate at the top of this document. For each item:
1. Confirm every file exists at the specified path
2. Run `python3 -m pytest server/tests/ -v` and paste full output
3. Run `npm run build` and paste output
4. Run `docker build -t zula-openhouse .` and paste final output
5. Run `docker run -p 8080:8080 -e ADMIN_PIN=9852 zula-openhouse` and curl the health check — paste output
6. If anything is missing, implement it now before declaring done
