# Open House App — Bug Fix Round 3

## Project Context

- **Project root:** `/Users/leetodd/Desktop/Projects/zula-openhouse/`
- **Backend:** Flask 3.x, raw sqlite3, port 8002
- **Frontend:** React 18, Vite 5, Tailwind 3
- **Dev commands:**
  - Backend: `python3 run.py` (from project root)
  - Frontend: `cd client && npm run dev -- --host` (from project root)
  - Tests: `python3 -m pytest server/tests/ -v` (from project root)

## Project-Specific Gotchas

| Gotcha | Correct | CC Will Do Instead |
|--------|---------|-------------------|
| Python executable on macOS | `python3` (always) | `python` |
| Database is raw sqlite3 | `get_db()` returns sqlite3 connection with `Row` factory | Assume SQLAlchemy |
| Admin PIN header | `X-Admin-Pin` | Invent other header names |
| `position` in queue_entries table | Monotonically increasing sequence number per station, never resets. NOT the guest's current place in line. | Treat as live queue position |

---

## ⛔ COMPLETION GATE — Read This First

This task is not complete until EVERY item below is implemented, tested, and verified.

1. ☐ `server/routes/registration.py` — `register_guest()` returns `position_in_queue` (not `position`) in each queue entry. `position_in_queue` is calculated as: count of WAITING entries at this station with `position < this_entry's_position`, plus 1.
2. ☐ `server/routes/registration.py` — `register_guest()` estimated wait uses `position_in_queue`: `estimated_wait_minutes = (position_in_queue - 1) * estimated_demo_minutes`.
3. ☐ `client/src/pages/Registration.jsx` — Confirmation screen renders `entry.position_in_queue` (not `entry.position`) for the "You're #N in line" text. This field name matches BOTH the registration response AND the polling response from `/api/queue/status/{guest_id}`.
4. ☐ `client/src/pages/AdminDashboard.jsx` — Guest Management panel appears ABOVE the Stats panel in the rendered page. Order top-to-bottom: Guest Management, Stats, Interest Management (collapsed), Station Management (collapsed).
5. ☐ [E] All existing tests pass: `python3 -m pytest server/tests/ -v` — paste full output.
6. ☐ [E] `npm run build` succeeds with no errors — paste output.
7. ☐ [E] Register a test guest via curl `POST /api/register` with at least one interest that has a demo station. Confirm the response contains `position_in_queue` (not `position`) and a non-zero `estimated_wait_minutes` when they are not first in line. Paste curl output.

If any of items 1–7 are not done, you are not done.

---

⚠️ DO NOT ask clarifying questions. DO NOT create discovery or exploration phases. The spec is complete. Start building with Task 1 immediately.

---

## TASK 1: Fix Queue Position Display (backend + frontend)

### Problem

Three bugs create a contradictory display on the guest confirmation screen:

1. The registration response returns `position` (raw DB sequence number that never resets) instead of `position_in_queue` (actual place in the waiting line). A guest can see "You're #4 in line" when they're actually #1 because the first 3 guests already completed.

2. The estimated wait calculation in `register_guest()` uses `waiting_count` (count of all WAITING entries at the station) which is correct math, but the displayed position contradicts it — "#4 in line" with "~0 min wait" makes no sense to the user.

3. After the confirmation screen polls `/api/queue/status/{guest_id}`, that endpoint returns `position_in_queue` but the frontend renders `entry.position` — a field that doesn't exist on the polling response, so it goes blank.

### Fix 1A: Backend — `server/routes/registration.py`

In the `register_guest()` function, after inserting the queue entry and calculating `estimated_wait`, replace the `position` field with `position_in_queue`:

**BEFORE (around the queue_entries.append block):**
```python
# Calculate estimated wait
waiting_count = db.execute(
    "SELECT COUNT(*) as cnt FROM queue_entries WHERE station_id = ? AND status = 'WAITING'",
    (station['id'],)
).fetchone()['cnt']
estimated_wait = (waiting_count - 1) * station['estimated_demo_minutes']

queue_entries.append({
    'station_name': station['name'],
    'position': position,
    'estimated_wait_minutes': estimated_wait
})
```

**AFTER:**
```python
# Calculate position_in_queue: how many WAITING entries at this station
# have a lower position than this guest's entry
ahead_count = db.execute(
    "SELECT COUNT(*) as cnt FROM queue_entries WHERE station_id = ? AND status = 'WAITING' AND position < ?",
    (station['id'], position)
).fetchone()['cnt']
position_in_queue = ahead_count + 1

estimated_wait = (position_in_queue - 1) * station['estimated_demo_minutes']

queue_entries.append({
    'station_name': station['name'],
    'position_in_queue': position_in_queue,
    'estimated_wait_minutes': estimated_wait
})
```

This makes the registration response match the polling response field name (`position_in_queue`) and gives the guest an accurate "You're #N in line" number.

### Fix 1B: Frontend — `client/src/pages/Registration.jsx`

In the confirmation screen (Step 3), change the position display:

**BEFORE:**
```jsx
<p className="text-sm text-teal font-medium">
  You're #{entry.position} in line
</p>
```

**AFTER:**
```jsx
<p className="text-sm text-teal font-medium">
  You're #{entry.position_in_queue} in line
</p>
```

This single field name now works for both the initial registration response and the polled queue status response.

---

## TASK 2: Reorder Dashboard Panels (`client/src/pages/AdminDashboard.jsx`)

Move the Guest Management panel above the Stats panel. The rendered order top-to-bottom should be:

1. **Guest Management** (expanded by default)
2. **Stats** (expanded by default)
3. **Interest Management** (collapsed by default)
4. **Station Management** (collapsed by default)
5. Export CSV button (bottom of page)

This is a JSX reorder only — move the Guest Management `<div>` block above the Stats `<div>` block. No logic changes needed. All state, handlers, and styles remain identical.

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate at the top of this document. For each item:
1. Confirm the change is implemented in the correct file
2. Run `python3 -m pytest server/tests/ -v` and paste full output
3. Run `npm run build` from the client directory and paste output
4. Register a test guest via curl and confirm `position_in_queue` is in the response — paste output
5. If anything is missing, implement it now before declaring done
