# Open House App — Session Handoff (2026-04-11)

## Project Overview

Zula Open House Event App — standalone Flask + React app for guest registration, demo queue management, and data capture at Zula's annual open house (**April 25, 2026**). Separate from Iris. Deployed to Fly.io.

**Project root:** `/Users/leetodd/Desktop/Projects/zula-openhouse/`
**Production URL:** `https://welcome.zulamodernmedspa.com`
**Fly.io fallback:** `https://zula-openhouse.fly.dev`
**Fly.io app name:** `zula-openhouse`

---

## Current State: DEPLOYED TO PRODUCTION ✅

### Phase 1: Backend — COMPLETE ✅
- 52 tests passing (`python3 -m pytest server/tests/ -v`)
- 5 admin route files, queue algorithm with full cascade logic

### Phase 2: Frontend — COMPLETE ✅
- React 18 + Vite + Tailwind
- Three screens: Registration (3-step), Queue Board, Admin Dashboard

### Phase 3: Deployment — COMPLETE ✅
- Deployed to Fly.io, `iad` region
- Persistent volume `openhouse_data` at `/data` for SQLite
- SSL cert issued for `welcome.zulamodernmedspa.com` via Let's Encrypt
- DNS configured at GoDaddy (A + AAAA records for `welcome` subdomain)
- Health check passing: `curl https://welcome.zulamodernmedspa.com/api/health`

### Infrastructure

| Component | Detail |
|-----------|--------|
| App name | `zula-openhouse` |
| Region | `iad` (Ashburn, Virginia) |
| Machine size | `shared-cpu-1x`, 256MB |
| Volume | `openhouse_data`, 1GB, encrypted |
| Machines | 1 (auto-stop disabled, min 1 running) |
| Gunicorn | 1 worker (SQLite requires single writer) |
| Port | 8080 internal |
| SSL | Let's Encrypt, auto-provisioned |
| Admin PIN | `9852` (set in fly.toml env vars) |

---

## Bug Fix Rounds Completed This Session

### Round 1 (openhouse_bugfix_prompt.md)
1. ✅ Negative `waited_minutes` — fixed UTC mismatch (`datetime.utcnow()` instead of `datetime.now()`) in `admin_queue.py`
2. ✅ `queued_station_ids` added to guest list endpoint in `admin_guests.py`
3. ✅ Stats polling flash — `isInitialStatsLoad` ref gates spinner on background refresh
4. ✅ Compact guest rows — single line: name left, Edit + Add to Queue right
5. ✅ Edit expands inline on tap
6. ✅ Add to Queue — inline dropdown filtered by `queued_station_ids`
7. ✅ Phone formatting — `(XXX) XXX-XXXX` display-only
8. ✅ Export CSV moved to bottom of page
9. ✅ Interest/Station management panels default collapsed

### Round 2 (openhouse_bugfix2_prompt.md)
1. ✅ Stats data shape mismatch — backend returns objects, frontend now uses `Object.entries()` instead of `.map()` on arrays
2. ✅ Station pills wrap — `flex-wrap` replaces `overflow-x-auto`, `whitespace-nowrap` removed

### Round 3 (openhouse_bugfix3_prompt.md)
1. ✅ Queue position display — `position_in_queue` (actual place in line) replaces raw `position` (DB sequence number) in both registration response and confirmation screen
2. ✅ Dashboard panel reorder — Guest Management above Stats

### Direct Fix (no prompt needed)
1. ✅ QueueBoard.jsx — CALLED/IN_DEMO banner timestamps parsed as UTC (`+ 'Z'` suffix) to fix negative minutes display on client side

---

## Management CLI (`manage.py`)

```bash
# Check guest count
fly ssh console --app zula-openhouse -C "python manage.py guest-count"

# Clear guest data only (preserves stations + interest categories)
fly ssh console --app zula-openhouse -C "python manage.py clear-guests --confirm"

# Nuclear reset (drops everything, re-seeds from scratch)
fly ssh console --app zula-openhouse -C "python manage.py reset-db --confirm"

# Backup database
fly ssh console --app zula-openhouse -C "python manage.py backup-db"

# Download database locally
fly ssh sftp get /data/openhouse.db ./openhouse-prod-backup.db --app zula-openhouse
```

**Important:** `clear-guests` is the right command for pre-event cleanup. It preserves any station/interest customizations Sarah and Leslie make. `reset-db` nukes everything back to seed defaults.

---

## How to Deploy Updates

```bash
cd ~/Desktop/Projects/zula-openhouse
git add -A && git commit -m "description" && fly deploy --app zula-openhouse
```

Verify: `curl https://welcome.zulamodernmedspa.com/api/health`

---

## Remaining TODO Before April 25

1. **Sarah/Leslie review stations and interest categories** — They will likely want modifications via the admin dashboard. Do this BEFORE any final `clear-guests` cleanup.
2. **Device testing on production** — iOS Safari, Chrome Android, iPad Safari, Samsung Internet against `welcome.zulamodernmedspa.com`.
3. **QR code generation** — URL: `https://welcome.zulamodernmedspa.com`, large enough for print signage (300+ DPI).
4. **Staff training** — Brief team on:
   - Registration URL and QR code
   - Admin PIN: `9852`
   - Queue Board at `/queue`: Call Next → Start Demo → Next cycle
   - Admin Dashboard at `/admin`: Guest Management, manual registration
5. **Pre-event cleanup** — `fly ssh console --app zula-openhouse -C "python manage.py clear-guests --confirm"`
6. **Event-day health check** — `curl https://welcome.zulamodernmedspa.com/api/health`

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Flask 3.x, raw sqlite3, Gunicorn (1 worker) |
| Frontend | React 18, Vite 5, Tailwind 3 |
| Database | SQLite with WAL mode on persistent Fly.io volume |
| Auth | Shared PIN via `X-Admin-Pin` header, sessionStorage on frontend |
| Deployment | Fly.io, Docker multi-stage build |
| Fonts | Outfit (display), Inter (body) |
| Dev ports | Flask: 8002, Vite: 5173 |
| Production | Port 8080 (Gunicorn), `welcome.zulamodernmedspa.com` |

---

## Dev Server Commands

```bash
# Terminal 1 (backend):
cd ~/Desktop/Projects/zula-openhouse && python3 run.py

# Terminal 2 (frontend):
cd ~/Desktop/Projects/zula-openhouse/client && npm run dev -- --host

# Tests:
cd ~/Desktop/Projects/zula-openhouse && python3 -m pytest server/tests/ -v
```

- Desktop: `http://localhost:5173/`
- Mobile: `http://<mac-ip>:5173/` (`ipconfig getifaddr en0`)
- Admin: `/admin` (PIN: 9852)
- Queue Board: `/queue`

---

## Files in Project

| File | Purpose |
|------|---------|
| `OPENHOUSE_APP_DESIGN.md` (project knowledge) | Complete system design — domain model, API contracts, queue algorithm, frontend screens |
| `implementation_prompt_design_rules.md` (project knowledge) | Prompt design rules with Rules 1-10 and Patterns 1-9 |
| `DEPLOY.md` | Production deployment runbook |
| `manage.py` | CLI: guest-count, clear-guests, reset-db, backup-db |
| `wsgi.py` | Gunicorn entry point |
| `openhouse_bugfix_prompt.md` | Bug fix round 1 (reference) |
| `openhouse_bugfix2_prompt.md` | Bug fix round 2 (reference) |
| `openhouse_bugfix3_prompt.md` | Bug fix round 3 (reference) |

---

## Handoff Prompt for Next Thread

```
Continuing work on the Zula Open House app. Review `2026-04-11_openhouse_session_handoff.md` in project knowledge for full context. The app is deployed to production at welcome.zulamodernmedspa.com. Remaining work: device testing, QR code generation, any additional UI fixes found during testing, staff training prep, and pre-event cleanup.
```
