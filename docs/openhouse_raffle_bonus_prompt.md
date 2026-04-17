# Implementation Prompt: Open House Raffle Bonus + Client Segmentation

**Project:** Zula Open House App (NOT Iris — different stack, different codebase)
**Project root:** `/Users/leetodd/Desktop/Projects/zula-openhouse/`
**Production URL:** `https://welcome.zulamodernmedspa.com`
**Event date:** April 25, 2026 (8 days out — deploy before EOD April 23)

## What's changing

Two new fields on the guest record, surfaced via two new yes/no toggles on registration Step 1:
1. **`is_existing_client`** — "Are you a current Zula client?" Replaces the "I'm a Zula Client" dropdown option; hides the referral dropdown when true.
2. **`brought_friend`** — "Did you bring a friend?" Honor system. Drives raffle entry count at export time.

Plus: existing guests where `referral_source = "I'm a Zula Client"` get backfilled to `is_existing_client = 1`. CSV export gains three new columns including a computed `raffle_entries` (1 or 3).

---

## ⛔ COMPLETION GATE — Read This First

This task is not complete until EVERY item below is implemented, tested, and verified.

1. ☐ **"I'm a Zula Client" is REMOVED** from the referral dropdown options in both the frontend component AND the backend validation whitelist. Grep the entire repo to confirm it appears in zero remaining code locations (backfilled DB rows are fine).
2. ☐ **Registration Step 1 renders TWO new required toggles** in this exact order after the phone field: (a) "Are you a current Zula client?" Yes/No, (b) "Did you bring a friend?" Yes/No. Both toggles start unselected. Submit button disabled until both answered.
3. ☐ **Helper text under the friend toggle** reads verbatim: *"You'll get 3 raffle entries instead of 1 if you brought a friend."* Small text, below the toggle, visible always (not conditional).
4. ☐ **Referral dropdown is conditionally hidden** — when "Are you a current Zula client?" = Yes, the "How did you hear about us?" dropdown does NOT render. When = No, it renders as before (minus "I'm a Zula Client").
5. ☐ **CSV export gains three columns:** `is_existing_client` (0/1), `brought_friend` (0/1), `raffle_entries` (1 or 3, computed as `3 if brought_friend else 1`). Column names exactly as listed.
6. ☐ Admin edit guest form includes inputs for `is_existing_client` and `brought_friend` (checkboxes or toggles, your pick — match existing admin form styling).
7. ☐ Admin manual registration form (`POST /api/admin/guests` flow) accepts and persists `is_existing_client` and `brought_friend`.
8. ☐ **[E] Migration adds two columns** to the `guest` table via `ALTER TABLE ADD COLUMN` (idempotent — safe to run twice). Paste output of `.schema guest` (SQLite) showing `is_existing_client INTEGER DEFAULT 0` and `brought_friend INTEGER DEFAULT 0` columns present.
9. ☐ **[E] Backfill completed:** all existing rows where `referral_source = "I'm a Zula Client"` have `is_existing_client = 1`. Paste the output of these two queries run after backfill:
   - `SELECT COUNT(*) FROM guest WHERE referral_source = "I''m a Zula Client";`
   - `SELECT COUNT(*) FROM guest WHERE is_existing_client = 1;`
   - These counts MUST match.
10. ☐ `POST /api/register` validates both new fields as required booleans. Missing either one returns 422 with a clear field-level error.
11. ☐ `POST /api/register` rejects `referral_source` when `is_existing_client = true`. If the client claims to be existing, referral source is irrelevant and should be stored as NULL.
12. ☐ **[E] API field name audit:** run curl against `POST /api/register` with a valid test payload. Paste the full request body, the response body, and point to the exact field names used (`is_existing_client`, `brought_friend` — NOT `isExistingClient`, `existing_client`, `friend`, `brought_a_friend`, etc.).
13. ☐ Regression tests added in `server/tests/`:
    - Registering with `brought_friend: true` → DB row has `brought_friend = 1`
    - Registering with `is_existing_client: true` → DB row has `is_existing_client = 1` AND `referral_source IS NULL` even if a value was sent
    - Registering without `brought_friend` → 422
    - Registering without `is_existing_client` → 422
    - CSV export contains all three new columns with correct values across a mix of guest states
    - Backfill migration test: insert a guest with `referral_source = "I'm a Zula Client"`, run migration, assert `is_existing_client = 1`
14. ☐ **[E] Full test suite passes:** `cd /Users/leetodd/Desktop/Projects/zula-openhouse && python3 -m pytest server/tests/ -v`. Paste the complete output including the summary line. All previously-passing tests (52 baseline) must still pass.
15. ☐ **[E] Frontend build passes:** `cd /Users/leetodd/Desktop/Projects/zula-openhouse/client && npm run build`. Paste build output.
16. ☐ Backend starts without errors on port 8002 — paste the startup log.

If any of items 1–16 are not done, you are not done.

---

## ⚠️ DO NOT ask clarifying questions. DO NOT create discovery or exploration phases.

The spec is complete. Start building with Task 1 immediately. Every question you're tempted to ask is answered below.

---

## Project-Specific Gotchas (Open House — differs from Iris)

| Gotcha | Correct | CC Will Do Instead |
|--------|---------|-------------------|
| Database layer | **Raw sqlite3** — `conn.execute(sql, params)` and `conn.commit()`. NO SQLAlchemy. NO ORM. NO `db.query(Model)`. | Use SQLAlchemy patterns from Iris/other projects |
| Migrations | Idempotent `ALTER TABLE ADD COLUMN` inside `init_db()`. Use the `PRAGMA table_info()` check pattern below so re-runs don't error. Production DB currently has no real registration data, so drop-and-recreate would also work — but ALTER is simpler and better form. | Unnecessarily rebuild schema, add migration framework (Alembic etc.) for a one-time change |
| Test run | `cd /Users/leetodd/Desktop/Projects/zula-openhouse && python3 -m pytest server/tests/ -v` | Run from wrong dir, use `pytest` alone, use `python` instead of `python3` |
| Python executable | `python3` always (explicit) | `python` — resolves to wrong version on macOS |
| Flask port | **8002** (this app) | 8001 (Iris), 5000, 8000 |
| Frontend build output | `server/static/` (served by Flask) | `client/dist/` (default Vite) |
| Vite start | `cd /Users/leetodd/Desktop/Projects/zula-openhouse && npm run dev` | `cd client && npm run dev` |
| Admin PIN | `9852` (already set in `.env` and `fly.toml`) | Generate new, ask for it |
| Field naming convention | snake_case for ALL API fields: `is_existing_client`, `brought_friend`, `raffle_entries` | camelCase (`isExistingClient`), shortened (`client`, `friend`), or invented variants |
| Registration endpoint | `POST /api/register` (NOT `/api/guests` or `/api/registrations`) | Invent a plausible path |
| Existing test count | 52 tests currently pass. New tests must ADD to this — total should be roughly 58-60 after this change. | Replace or consolidate existing tests, breaking baseline |
| Backfill SQL string literal | `"I'm a Zula Client"` — note the apostrophe. Escape correctly in SQL (`"I''m a Zula Client"` in SQLite string literal) and in Python (`"I'm a Zula Client"` or `'I\'m a Zula Client'`) | Strip the apostrophe or miss the escape |

---

## TASK 1: Schema Migration + Backfill

### Deliverables

1. Add `is_existing_client INTEGER DEFAULT 0` to `guest` table
2. Add `brought_friend INTEGER DEFAULT 0` to `guest` table
3. Backfill: set `is_existing_client = 1` for all rows where `referral_source = "I'm a Zula Client"`
4. Idempotent — running twice must not error, must not double-apply

### Implementation Pattern

Add an idempotent migration block to the database initialization path. Find where `init_db()` is defined and where the `guest` table is created. Add the new columns using a pattern that checks whether the column exists before adding.

**SQLite idempotent ALTER pattern:**
```python
def _column_exists(conn, table, column):
    cursor = conn.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())

def _apply_migrations(conn):
    if not _column_exists(conn, 'guest', 'is_existing_client'):
        conn.execute("ALTER TABLE guest ADD COLUMN is_existing_client INTEGER DEFAULT 0")
    if not _column_exists(conn, 'guest', 'brought_friend'):
        conn.execute("ALTER TABLE guest ADD COLUMN brought_friend INTEGER DEFAULT 0")
    # Backfill — safe to run multiple times (idempotent because of the WHERE clause)
    conn.execute("""
        UPDATE guest
        SET is_existing_client = 1
        WHERE referral_source = 'I''m a Zula Client'
          AND is_existing_client = 0
    """)
    conn.commit()
```

Call `_apply_migrations(conn)` inside `init_db()` AFTER `CREATE TABLE IF NOT EXISTS guest (...)` runs. Call it before any seed data runs.

### Verification

Run locally:
```bash
cd /Users/leetodd/Desktop/Projects/zula-openhouse
python3 -c "from server.db import init_db; init_db()"
sqlite3 <path-to-local-db> ".schema guest"
sqlite3 <path-to-local-db> "SELECT COUNT(*) FROM guest WHERE is_existing_client = 1;"
```

Paste the schema output and the count. Paste in completion gate items 8 and 9.

### Production Deployment Command

Include this command in your final summary for Lee to run after merge (he deploys via `fly deploy`, and the migration runs automatically at app startup since it's inside `init_db()` — this command is a manual backup path if he wants to trigger it without a redeploy):

```bash
fly ssh console -a zula-openhouse -C "python3 -c 'from server.db import init_db; init_db()'"
```

Adapt the import path if `init_db` lives somewhere other than `server.db`.

---

## TASK 2: Backend API Changes

### 2.1 `POST /api/register` — accept new fields

**Updated request body:**
```json
{
  "first_name": "Jane",
  "last_name": "Smith",
  "email": "jane@example.com",
  "phone": "2565551234",
  "email_consent": true,
  "is_existing_client": false,
  "brought_friend": true,
  "referral_source": "Social Media",
  "interest_ids": [1, 3]
}
```

**Validation rules (adding to existing validation):**

| Field | Type | Required? | Rule |
|---|---|---|---|
| `is_existing_client` | boolean | **yes** | Must be explicitly `true` or `false`. Missing → 422 |
| `brought_friend` | boolean | **yes** | Must be explicitly `true` or `false`. Missing → 422 |
| `referral_source` | string | conditional | If `is_existing_client == true`: store as NULL regardless of what was sent. If `is_existing_client == false`: validate against whitelist `["Friend/Family", "Social Media", "Google", "Drove By", "Other"]` (note: "I'm a Zula Client" REMOVED). Optional even when `is_existing_client = false`. |

**Success response (201):** unchanged shape; no new fields in the response.

**Error responses:** 422 with existing format:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "is_existing_client is required",
    "request_id": "..."
  }
}
```

### 2.2 `PUT /api/admin/guests/{id}` — accept new fields

Accept `is_existing_client` and `brought_friend` in the update payload. Same validation as register, except both are OPTIONAL for admin updates (admin may update only one field without re-sending everything).

When admin sets `is_existing_client = true`, also null out `referral_source` (same behavior as registration).

### 2.3 `POST /api/admin/guests` — accept new fields

Same acceptance + validation as `POST /api/register`.

### 2.4 CSV Export — add three columns

Find the export endpoint (likely in `server/routes/admin_export.py`). The CSV currently has columns like `first_name`, `last_name`, `email`, `phone`, `email_consent`, `referral_source`, `registered_at`, plus interest/demo completion fields.

**Add three new columns in this exact order, after `referral_source`:**

| Column | Value |
|---|---|
| `is_existing_client` | `1` or `0` from the DB |
| `brought_friend` | `1` or `0` from the DB |
| `raffle_entries` | Computed Python-side: `3 if guest['brought_friend'] else 1` |

Header row must use these exact column names.

### 2.5 Regression tests (add to `server/tests/`)

Add tests to the appropriate test file (likely `test_registration.py` or `test_guests.py` — find the file that has the existing register tests and add alongside them).

```python
def test_register_with_brought_friend_true_stores_1(client):
    resp = client.post('/api/register', json={
        'first_name': 'Test', 'last_name': 'User',
        'email': 'test_bf@example.com', 'email_consent': True,
        'is_existing_client': False, 'brought_friend': True,
        'referral_source': 'Social Media', 'interest_ids': []
    })
    assert resp.status_code == 201
    # Verify DB state — use the app's db access pattern
    guest = <fetch by email>
    assert guest['brought_friend'] == 1

def test_register_existing_client_nulls_referral_source(client):
    resp = client.post('/api/register', json={
        'first_name': 'Test', 'last_name': 'User',
        'email': 'test_ec@example.com', 'email_consent': True,
        'is_existing_client': True, 'brought_friend': False,
        'referral_source': 'Social Media',  # Should be ignored
        'interest_ids': []
    })
    assert resp.status_code == 201
    guest = <fetch by email>
    assert guest['is_existing_client'] == 1
    assert guest['referral_source'] is None

def test_register_missing_is_existing_client_returns_422(client):
    resp = client.post('/api/register', json={
        'first_name': 'Test', 'last_name': 'User',
        'email': 'test_m1@example.com', 'email_consent': True,
        'brought_friend': False, 'interest_ids': []
    })
    assert resp.status_code == 422

def test_register_missing_brought_friend_returns_422(client):
    resp = client.post('/api/register', json={
        'first_name': 'Test', 'last_name': 'User',
        'email': 'test_m2@example.com', 'email_consent': True,
        'is_existing_client': False, 'interest_ids': []
    })
    assert resp.status_code == 422

def test_register_rejects_im_a_zula_client_referral_source(client):
    # Even for non-existing clients, this value is no longer accepted
    resp = client.post('/api/register', json={
        'first_name': 'Test', 'last_name': 'User',
        'email': 'test_rej@example.com', 'email_consent': True,
        'is_existing_client': False, 'brought_friend': False,
        'referral_source': "I'm a Zula Client",
        'interest_ids': []
    })
    assert resp.status_code == 422

def test_csv_export_includes_new_columns(client, admin_pin):
    # Seed: one existing client, one new client who brought friend, one new client alone
    # (setup omitted — use existing test fixtures)
    resp = client.get('/api/admin/export', headers={'X-Admin-PIN': admin_pin})
    assert resp.status_code == 200
    csv_text = resp.data.decode()
    header = csv_text.split('\n')[0]
    assert 'is_existing_client' in header
    assert 'brought_friend' in header
    assert 'raffle_entries' in header
    # Verify raffle_entries computed correctly
    rows = csv_text.split('\n')[1:]
    # Find the row for the guest who brought a friend — assert raffle_entries = 3
    # Find the row for the guest who did not — assert raffle_entries = 1

def test_backfill_sets_is_existing_client_for_existing_zula_clients(tmp_db_path):
    # Create a fresh DB, simulate a pre-migration guest row, run init_db, verify backfill
    # (setup depends on existing test patterns — adapt to project conventions)
    pass
```

Adapt to the project's existing test patterns (fixtures, db access, etc.). Do NOT invent new test infrastructure.

---

## TASK 3: Frontend Registration Form + Admin Forms

### 3.1 Registration Step 1 — new toggle components

The file is `client/src/pages/Registration.jsx`. Multi-step flow — find the Step 1 section (contact info fields) and add the new toggles there.

**Required order of fields in Step 1:**

1. First Name (existing)
2. Last Name (existing)
3. Email (existing)
4. Phone (existing, optional)
5. **NEW:** "Are you a current Zula client?" Yes/No toggle
6. **NEW (conditional):** "How did you hear about us?" dropdown — render ONLY when toggle above is "No". Remove "I'm a Zula Client" from options.
7. **NEW:** "Did you bring a friend?" Yes/No toggle + helper text
8. Email consent checkbox (existing)
9. "Next →" button (existing) — disabled until both new toggles have a selection

### 3.2 Yes/No Toggle Component Spec

Create a reusable component `client/src/components/YesNoToggle.jsx` (if one doesn't already exist — grep for existing toggle/segmented components first).

**Props:**
- `label` (string, required)
- `value` (`true | false | null`, controlled)
- `onChange` (function, required)
- `helperText` (string, optional)

**Markup:**
```jsx
<div className="mb-4">
  <label className="block text-sm font-medium text-zula-ink mb-2">
    {label}
  </label>
  <div className="flex gap-2">
    <button
      type="button"
      onClick={() => onChange(true)}
      className={`flex-1 py-3 px-4 rounded-lg border-2 transition font-medium ${
        value === true
          ? 'bg-zula-teal text-white border-zula-teal'
          : 'bg-white text-zula-ink border-zula-taupe hover:border-zula-teal'
      }`}
    >
      Yes
    </button>
    <button
      type="button"
      onClick={() => onChange(false)}
      className={`flex-1 py-3 px-4 rounded-lg border-2 transition font-medium ${
        value === false
          ? 'bg-zula-teal text-white border-zula-teal'
          : 'bg-white text-zula-ink border-zula-taupe hover:border-zula-teal'
      }`}
    >
      No
    </button>
  </div>
  {helperText && (
    <p className="mt-1 text-xs text-zula-ink/60">{helperText}</p>
  )}
</div>
```

**Adapt Tailwind classes to match existing form styling in the codebase.** If existing form buttons use different colors/sizes/border patterns, match those. The spec above is a fallback if no existing toggle pattern is found.

### 3.3 Usage in Registration Step 1

```jsx
const [isExistingClient, setIsExistingClient] = useState(null);
const [broughtFriend, setBroughtFriend] = useState(null);

// In validation:
const canSubmit = (
  firstName && lastName && email && emailConsent &&
  isExistingClient !== null && broughtFriend !== null
);

// In the form, after phone field:
<YesNoToggle
  label="Are you a current Zula client?"
  value={isExistingClient}
  onChange={setIsExistingClient}
/>

{isExistingClient === false && (
  <div className="mb-4">
    <label>How did you hear about us?</label>
    <select value={referralSource} onChange={(e) => setReferralSource(e.target.value)}>
      <option value="">-- Select --</option>
      <option value="Friend/Family">Friend/Family</option>
      <option value="Social Media">Social Media</option>
      <option value="Google">Google</option>
      <option value="Drove By">Drove By</option>
      <option value="Other">Other</option>
      {/* "I'm a Zula Client" REMOVED */}
    </select>
  </div>
)}

<YesNoToggle
  label="Did you bring a friend?"
  value={broughtFriend}
  onChange={setBroughtFriend}
  helperText="You'll get 3 raffle entries instead of 1 if you brought a friend."
/>
```

### 3.4 POST payload — include new fields

When Step 1 + Step 2 submit to `POST /api/register`, the request body must include:
```json
{
  ...existing fields...,
  "is_existing_client": <boolean>,
  "brought_friend": <boolean>,
  "referral_source": <string or null — null if is_existing_client is true>
}
```

If `is_existing_client === true`, send `referral_source: null` (do not send the dropdown value even if the user flipped the toggle back and forth).

### 3.5 Admin Edit Guest Form

The admin edit form lives in `client/src/pages/AdminDashboard.jsx`. Add two inputs to the guest edit section:

- Checkbox or toggle labeled "Existing Zula client"
- Checkbox or toggle labeled "Brought a friend"

Match the existing admin form styling (the admin dashboard likely uses more compact inputs than the guest-facing form).

Persist via `PUT /api/admin/guests/{id}` with the new fields.

### 3.6 Admin Manual Registration

Same file (`client/src/pages/AdminDashboard.jsx`). Per REQ-14, staff can register guests from admin. Add the same two toggles/checkboxes to that flow, posting to `POST /api/admin/guests`.

---

## Files to Change (confirmed paths)

**Backend:**
- `server/db.py` — add migration block to `init_db()` (confirm path by grepping for `init_db` definition; may be `server/database.py` or inside `server/__init__.py`)
- `server/routes/registration.py` — update `POST /api/register` validation
- `server/routes/admin_guests.py` — update admin manual register + update endpoints
- `server/routes/admin_export.py` — add three CSV columns
- `server/tests/` — add regression tests to the appropriate existing test file (grep for `test_register` or similar to locate)

**Frontend:**
- `client/src/pages/Registration.jsx` — add two toggles + conditional referral dropdown
- `client/src/components/YesNoToggle.jsx` — NEW reusable toggle component (grep `client/src/components/` for existing toggle patterns first; only create if none exists)
- `client/src/pages/AdminDashboard.jsx` — add fields to guest edit form AND to manual registration form

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate at the top of this document. For each item:

1. Confirm the file exists at the path stated (or the functionally equivalent file — this project's exact layout may vary).
2. Confirm the specified behavior is implemented (run the code, don't just inspect it).
3. Confirm all `[E]` items have pasted evidence in your completion report.
4. Confirm the full 52-test baseline + new tests all pass together.
5. Confirm `grep -r "I'm a Zula Client" client/src/ server/` returns only the backfill SQL string and migration-related code — no UI or validation list references.
6. If anything is missing, implement it now before declaring done.

When declaring done, your completion report must include:
- The `.schema guest` output showing both new columns
- The before/after backfill counts (item 9)
- A curl demo of `POST /api/register` with the new fields (item 12)
- The full `pytest` output (item 14)
- The `npm run build` output (item 15)

Then, at the very end of your completion report, include the **production deployment command Lee will run** to apply the migration to the live database:

```bash
fly ssh console -a zula-openhouse -C "python3 -c 'from server.db import init_db; init_db()'"
```

(Adapt the import path if `init_db` lives somewhere other than `server.db`.)
