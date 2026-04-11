# Open House App — Bug Fix Round 2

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

---

## ⛔ COMPLETION GATE — Read This First

This task is not complete until EVERY item below is implemented, tested, and verified.

1. ☐ `client/src/pages/AdminDashboard.jsx` — "Registrations by Interest" section renders data correctly. The frontend iterates over the `registrations_by_interest` object using `Object.entries()`, displaying each key as the label and each value as the count.
2. ☐ `client/src/pages/AdminDashboard.jsx` — "Registrations by Referral Source" section renders data correctly. The frontend iterates over the `registrations_by_referral` object using `Object.entries()`, displaying each key as the source and each value as the count.
3. ☐ `client/src/pages/AdminDashboard.jsx` — Both sections show data when the backend returns populated objects (not "No data" when data exists).
4. ☐ `client/src/pages/QueueBoard.jsx` — Station pills container uses `flex-wrap` instead of `overflow-x-auto`. All station pills are visible without horizontal scrolling on narrow viewports (iPad portrait, mobile).
5. ☐ `client/src/pages/QueueBoard.jsx` — Station pill buttons do NOT have `whitespace-nowrap` class.
6. ☐ [E] `npm run build` succeeds with no errors — paste output.
7. ☐ [E] All existing tests pass: `python3 -m pytest server/tests/ -v` — paste full output.

If any of items 1–7 are not done, you are not done.

---

⚠️ DO NOT ask clarifying questions. DO NOT create discovery or exploration phases. The spec is complete. Start building with Task 1 immediately.

---

## TASK 1: Fix Stats Data Shape Mismatch (`client/src/pages/AdminDashboard.jsx`)

### Root Cause

The backend `GET /api/admin/stats` returns `registrations_by_interest` and `registrations_by_referral` as **plain objects** (dictionaries):

```json
{
  "registrations_by_interest": {"Hair Restoration": 2, "Anti-Aging": 1},
  "registrations_by_referral": {"Friend": 2, "Not specified": 1}
}
```

The frontend treats them as **arrays** and calls `.length` and `.map()`:

```javascript
// BROKEN — .length on an object is undefined, so this always shows "No data"
stats.registrations_by_interest.length > 0
stats.registrations_by_interest.map((item) => ...)
```

### Fix

Replace the array iteration with `Object.entries()` for both sections. Do NOT change the backend — the backend shape is fine.

**Registrations by Interest — BEFORE:**
```javascript
{stats.registrations_by_interest.length > 0 ? (
  stats.registrations_by_interest.map((item, idx) => (
    <div key={idx} className="...">
      <span className="text-sm">{item.label}</span>
      ...
      <span className="...">{item.count}</span>
    </div>
  ))
) : (
  <p className="...">No data</p>
)}
```

**Registrations by Interest — AFTER:**
```javascript
{Object.keys(stats.registrations_by_interest).length > 0 ? (
  Object.entries(stats.registrations_by_interest).map(([label, count], idx) => (
    <div key={idx} className="...">
      <span className="text-sm">{label}</span>
      <div className="flex items-center gap-2">
        <div className="h-2 w-24 bg-teal/20 rounded overflow-hidden">
          <div
            className="h-full bg-teal"
            style={{
              width: `${
                (count /
                  Math.max(
                    ...Object.values(stats.registrations_by_interest)
                  )) *
                100
              }%`,
            }}
          />
        </div>
        <span className="text-sm text-ink-light w-8">{count}</span>
      </div>
    </div>
  ))
) : (
  <p className="...">No data</p>
)}
```

**Registrations by Referral Source — BEFORE:**
```javascript
{stats.registrations_by_referral.length > 0 ? (
  stats.registrations_by_referral.map((item, idx) => (
    <div key={idx} className="...">
      <span className="text-sm">{item.source}</span>
      <span className="...">{item.count}</span>
    </div>
  ))
) : (
  <p className="...">No data</p>
)}
```

**Registrations by Referral Source — AFTER:**
```javascript
{Object.keys(stats.registrations_by_referral).length > 0 ? (
  Object.entries(stats.registrations_by_referral).map(([source, count], idx) => (
    <div key={idx} className="...">
      <span className="text-sm">{source}</span>
      <span className="text-sm text-ink-light">{count}</span>
    </div>
  ))
) : (
  <p className="...">No data</p>
)}
```

**Important:** Keep the existing Tailwind classes, layout structure, and bar chart styling intact. Only change the data access pattern from array to object.

---

## TASK 2: Fix Station Pills Wrapping (`client/src/pages/QueueBoard.jsx`)

### Root Cause

The station selector container uses `overflow-x-auto` which creates a horizontal scroll area. Combined with `whitespace-nowrap` on each pill button, the pills extend off-screen on narrow viewports (iPad portrait, phone) with no visual indication that more stations exist.

### Fix

In the station selector container div (currently around the return statement):

**BEFORE:**
```jsx
<div className="flex gap-2 overflow-x-auto pb-2 px-4 pt-4 border-b border-gray-200">
```

**AFTER:**
```jsx
<div className="flex flex-wrap gap-2 pb-2 px-4 pt-4 border-b border-gray-200">
```

And on each station pill button, remove `whitespace-nowrap`:

**BEFORE:**
```jsx
className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors ${
```

**AFTER:**
```jsx
className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
```

This allows pills to wrap naturally to a second row on narrow screens. Five stations across two rows is perfectly readable on iPad portrait.

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate at the top of this document. For each item:
1. Confirm the change is implemented in the correct file
2. Run `python3 -m pytest server/tests/ -v` and paste full output
3. Run `npm run build` from the client directory and paste output
4. If anything is missing, implement it now before declaring done
