# Open House App — Bug Fix & UX Polish Prompt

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
| Test database | Tests use in-memory SQLite or temp file | Connect to dev database |
| `datetime('now')` in SQLite | Returns UTC | Assume local time |

---

## ⛔ COMPLETION GATE — Read This First

This task is not complete until EVERY item below is implemented, tested, and verified.

1. ☐ `server/routes/admin_queue.py` — `get_queue()` calculates `waited_minutes` using UTC-aware comparison. No negative values for recent entries.
2. ☐ `server/routes/admin_guests.py` — `list_guests()` returns a `queued_station_ids` array (list of station IDs the guest is already queued for) in each guest object.
3. ☐ `client/src/pages/AdminDashboard.jsx` — Stats panel does NOT show `<LoadingSpinner />` on background refresh polls. Spinner only appears on initial load.
4. ☐ `client/src/pages/AdminDashboard.jsx` — Each guest row is a single compact line: `First Last` on the left, `Edit` and `Add to Queue` buttons on the right. No email, phone, interest count, or demo count visible in the row.
5. ☐ `client/src/pages/AdminDashboard.jsx` — Clicking `Edit` on a guest row expands that row inline to show the existing edit form fields (first name, last name, email, phone, Save, Cancel). Collapsing when Save or Cancel is clicked. This is the existing behavior, just gated behind the compact row.
6. ☐ `client/src/pages/AdminDashboard.jsx` — Clicking `Add to Queue` opens an inline dropdown/popover directly on that row showing only active stations the guest is NOT already queued for (filtered using `queued_station_ids` from the API response). Tapping a station name calls `handleAddGuestToQueue(guestId, stationId)` and closes the dropdown. If no stations are available, show "Already in all queues" disabled text.
7. ☐ `client/src/pages/AdminDashboard.jsx` — Phone numbers displayed anywhere in the admin dashboard are formatted as `(XXX) XXX-XXXX` for 10-digit US numbers. Non-10-digit numbers display as-is.
8. ☐ `client/src/pages/AdminDashboard.jsx` — "Export Guest Data (CSV)" button is NOT in the Stats panel. It is at the very bottom of the page as a standalone button.
9. ☐ `client/src/pages/AdminDashboard.jsx` — Default panel states on load: Stats = expanded, Guest Management = expanded, Interest Management = collapsed, Station Management = collapsed.
10. ☐ [E] All existing tests pass: `python3 -m pytest server/tests/ -v` — paste full output.
11. ☐ [E] `npm run build` succeeds with no errors — paste output.
12. ☐ [E] API field name audit: curl `GET /api/admin/guests` and confirm `queued_station_ids` is present in each guest object. Paste curl output.

If any of items 1–12 are not done, you are not done.

---

⚠️ DO NOT ask clarifying questions. DO NOT create discovery or exploration phases. The spec is complete. Start building with Task 1 immediately.

---

## TASK 1: Backend Fixes (2 files)

### Fix 1A: Negative `waited_minutes` in `server/routes/admin_queue.py`

**Root cause:** `datetime.now()` returns local time, but `created_at` is stored via SQLite's `datetime('now')` which returns UTC. The subtraction produces negative values when the server is behind UTC.

**Fix:** Replace `datetime.now()` with `datetime.utcnow()` in the `get_queue()` function. There are TWO places this occurs:

1. The `elapsed_minutes` calculation for `current_demo` (around line 42):
```python
# BEFORE (broken):
elapsed_minutes = int((datetime.now() - datetime.fromisoformat(current_demo['called_at'].replace('Z', '+00:00'))).total_seconds() / 60)

# AFTER (fixed):
elapsed_minutes = int((datetime.utcnow() - datetime.fromisoformat(current_demo['called_at'].replace('Z', '+00:00').replace('+00:00', ''))).total_seconds() / 60)
```

2. The `waited_minutes` calculation in the queue entry loop (around line 80):
```python
# BEFORE (broken):
created = datetime.fromisoformat(entry['created_at'].replace('Z', '+00:00'))
waited_minutes = int((datetime.now() - created).total_seconds() / 60)

# AFTER (fixed):
created = datetime.fromisoformat(entry['created_at'].replace('Z', '').replace('+00:00', ''))
waited_minutes = int((datetime.utcnow() - created).total_seconds() / 60)
```

**Important:** The `created_at` values from SQLite's `datetime('now')` are naive UTC strings like `"2026-04-10 14:30:00"` — they have no timezone suffix. The `.replace('Z', '').replace('+00:00', '')` ensures we parse them as naive datetimes, then compare against `datetime.utcnow()` (also naive UTC). Both sides are naive UTC = correct subtraction.

Also apply the same fix to any other `datetime.now()` usage in this file if present.

### Fix 1B: Add `queued_station_ids` to guest list in `server/routes/admin_guests.py`

In the `list_guests()` function, after fetching each guest, query for their active queue station IDs:

```python
# For each guest in the result loop, add:
queued = db.execute(
    "SELECT station_id FROM queue_entries WHERE guest_id = ? AND status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')",
    (guest['id'],)
).fetchall()
```

Add to the guest dict:
```python
'queued_station_ids': [row['station_id'] for row in queued]
```

The final guest object shape should be:
```json
{
  "id": 1,
  "first_name": "Jane",
  "last_name": "Smith",
  "email": "jane@example.com",
  "phone": "2565551234",
  "referral_source": "Friend",
  "registered_at": "2026-04-10T14:30:00",
  "interest_count": 3,
  "demos_completed": 1,
  "demos_pending": 2,
  "queued_station_ids": [1, 3]
}
```

---

## TASK 2: Frontend Fixes (`client/src/pages/AdminDashboard.jsx`)

### Fix 2A: Stats polling flash

The current code sets `setStatsLoading(true)` in `loadStats`, which replaces the stats content with `<LoadingSpinner />` every 30 seconds.

**Fix:** Add an `isInitialStatsLoad` ref to distinguish first load from polls:

```javascript
import { useState, useEffect, useCallback, useRef } from 'react';

// Near top of component:
const isInitialStatsLoad = useRef(true);

// In loadStats:
const loadStats = useCallback(async () => {
  if (isInitialStatsLoad.current) {
    setStatsLoading(true);
  }
  try {
    const data = await api.get('/api/admin/stats');
    setStats(data);
  } catch (err) {
    showToast('Failed to load stats', 'error');
  } finally {
    setStatsLoading(false);
    isInitialStatsLoad.current = false;
  }
}, [showToast]);
```

This way the spinner only appears on the very first fetch. Background polls silently replace the data.

### Fix 2B: Compact guest rows

Replace the current guest card layout with a single-line compact row:

**View mode (not editing):**
```
┌─────────────────────────────────────────────────┐
│  Jane Smith                    [Edit] [Add to Q] │
└─────────────────────────────────────────────────┘
```

- Guest name: `text-sm font-medium` — `{guest.first_name} {guest.last_name}`
- Buttons: `text-teal text-sm font-medium`, right-aligned
- The entire row is a single `flex items-center justify-between` div with `py-2 border-b border-gray-100`
- No email, phone, interest count, or demo progress visible in the compact row

**Edit mode (when Edit is clicked):**
The row expands to show the existing edit form fields: first_name, last_name, email, phone (formatted), Save, Cancel. This is the exact same edit form that exists today — it just only appears when Edit is tapped.

### Fix 2C: Add to Queue inline dropdown

When "Add to Queue" is clicked on a guest row:

1. A small dropdown appears below the button (or inline in the row) showing active stations filtered by `queued_station_ids`:
```javascript
const availableStations = stations.filter(
  (s) => s.is_active && !guest.queued_station_ids?.includes(s.id)
);
```

2. Each station is a tappable row in the dropdown: station name, tap to add.

3. If `availableStations.length === 0`, show disabled text: "Already in all queues"

4. Tapping a station calls `handleAddGuestToQueue(guest.id, station.id)` and closes the dropdown.

5. Only one dropdown is open at a time (clicking Add to Queue on a different guest closes the previous one).

**State management:** Add `const [queueDropdownGuestId, setQueueDropdownGuestId] = useState(null);` to track which guest's dropdown is open. Clicking "Add to Queue" toggles it: if already open for this guest, close it; otherwise open it for this guest and close any other.

**Dropdown styling:**
```
absolute right-0 mt-1 bg-white border border-gray-200 rounded-lg shadow-lg z-10 min-w-[200px]
```

Each station option:
```
px-4 py-2 text-sm hover:bg-gray-50 cursor-pointer
```

### Fix 2D: Phone number formatting

Create a utility function (can be inline in AdminDashboard.jsx or a small util):

```javascript
function formatPhone(phone) {
  if (!phone) return '';
  const digits = phone.replace(/\D/g, '');
  if (digits.length === 10) {
    return `(${digits.slice(0, 3)}) ${digits.slice(3, 6)}-${digits.slice(6)}`;
  }
  return phone; // Return as-is for non-standard lengths
}
```

Apply this function anywhere phone is displayed in AdminDashboard.jsx. Currently phone appears in:
- Guest card view mode (being removed from compact row, but still in edit mode display if you show it anywhere)
- The edit form inputs should NOT format the stored value — only display formatting

**Note:** The edit form's phone input should show the raw value for editing. Formatting is display-only.

### Fix 2E: Move Export CSV button

Remove the Export button from the Stats panel. Place it at the very bottom of the page, after the Station Management panel, as a standalone element:

```jsx
{/* Export — bottom of page */}
<div className="mt-6 text-center">
  <button
    onClick={handleExport}
    className="inline-flex items-center gap-2 px-4 py-2 bg-teal text-white rounded-lg text-sm font-medium hover:bg-teal-mid"
  >
    ↓ Export Guest Data (CSV)
  </button>
</div>
```

### Fix 2F: Default panel collapse states

Change the initial state of `expandedPanels`:

```javascript
// BEFORE:
const [expandedPanels, setExpandedPanels] = useState({
  stats: true,
  guests: true,
  interests: true,
  stations: true,
});

// AFTER:
const [expandedPanels, setExpandedPanels] = useState({
  stats: true,
  guests: true,
  interests: false,
  stations: false,
});
```

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate at the top of this document. For each item:
1. Confirm the file exists and the change is implemented
2. Confirm the specified behavior works
3. Run `python3 -m pytest server/tests/ -v` and paste full output
4. Run `npm run build` from the client directory and paste output
5. Curl `GET /api/admin/guests` with the admin PIN header and confirm `queued_station_ids` is in the response — paste output
6. If anything is missing, implement it now before declaring done
