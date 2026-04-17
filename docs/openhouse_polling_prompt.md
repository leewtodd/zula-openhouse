# Implementation Prompt: Real-Time Queue Updates via Polling

**Project:** Zula Open House App
**Project root:** `/Users/leetodd/Desktop/Projects/zula-openhouse/`
**Dependency:** Merges cleanly on top of the raffle-bonus PR and the confirmation-screen fix PR. If either is unmerged, rebase first.

## What's broken

Two symptoms, one root cause: the app has no real-time update mechanism.

1. **Admin queue board** — station pill badges do not update as guests move through the queue. Only a manual page refresh reflects current state.
2. **Guest confirmation screen** — queue position and estimated wait time are frozen at registration time. The guest has no signal when they've been called at a station.

Both are unacceptable for event-day operation. Staff need to trust the admin board; guests need to know when it's their turn.

## What should happen

Polling. Admin queue board polls every **3 seconds**. Guest confirmation polls every **5 seconds**. Both pause when the browser tab is hidden (visibility API) and resume on return. When a guest's status at any station flips to `CALLED`, the confirmation screen displays a prominent, unmissable visual state — NOT a toast, NOT a notification, NOT audio. Just a loud on-screen state change.

No SSE, no WebSockets, no push notifications. Polling against the existing GET endpoints against the existing single-worker gunicorn + sqlite backend.

---

## ⛔ COMPLETION GATE — Read This First

1. ☐ **New file exists:** `client/src/hooks/usePolling.js` — reusable hook that wraps setInterval + visibility API. Exported as default. (See Task 1 for spec.)
2. ☐ **Confirmation.jsx polls** `GET /api/queue/status/{guest_id}` (or whatever endpoint is confirmed during diagnosis — see Task 2) every **5 seconds**. Verified by opening the confirmation screen in a dev environment and watching the network tab show repeating requests at ~5s intervals.
3. ☐ **Confirmation.jsx renders a distinct CALLED state** — when any queue entry's status is `CALLED`, that entry is visually prominent. Specifically: teal or merlot accent background, larger text, the words `"YOU'RE UP — HEAD TO {station_name}"` in place of the position/wait display. Must be obviously different from WAITING — not a subtle border change.
4. ☐ **Admin queue board polls** its queue state endpoint every **3 seconds**. Verified the same way — network tab shows repeating requests.
5. ☐ **Polling stops when tab is hidden** (both Confirmation and admin). When the tab returns to visible, polling resumes with an immediate fetch (no 3–5s wait for the first post-return update).
6. ☐ **Polling cleanup on unmount** — when the component unmounts, `clearInterval` runs. Verified by navigating away from the page and confirming the network tab stops showing requests for that endpoint.
7. ☐ **[E] Interface contract verification** — paste actual curl output from both endpoints used (admin queue state + guest queue status). Confirm every field name referenced in JSX matches exactly. Field names of note from prior bug-fix rounds: `position_in_queue`, `waited_minutes`, `queue` (not `queue_entries`), `status` (values like `WAITING`, `CALLED`, `IN_DEMO`, `COMPLETED`, `ON_HOLD`).
8. ☐ **[E] Diagnosis of admin-side endpoint** — in your completion report, state which endpoint the admin queue board was ALREADY calling on page load, and confirm whether its response shape contains enough data to render the pill badges correctly. If the existing endpoint is sufficient, use it. If not, state why and add a second endpoint call.
9. ☐ **[E] Optional: optimistic update check** — in your diagnosis, note whether `POST /api/admin/queue/next` (or the equivalent) already returns updated state for multiple stations in its response. If yes, apply that state immediately to eliminate the 3-second cascade delay for the admin's own clicks. If no, polling alone covers it — state this in the report and move on. Don't invent an optimistic layer that isn't cleanly supported by the existing API.
10. ☐ Guest status state variants in Confirmation.jsx handled correctly (see Task 2, section 2.3):
    - `WAITING` → position + wait
    - `CALLED` → prominent "YOU'RE UP" state
    - `IN_DEMO` → quiet "In your demo" state
    - `COMPLETED` → muted/struck-through
    - `ON_HOLD` → same as WAITING (do not expose ON_HOLD to guest)
    - `NO_SHOW` → hide the row
11. ☐ Admin pill badges reflect live data — if a guest is called at Station A, the count/badge on Station A's pill updates within 3s without refresh.
12. ☐ **[E] Full test suite passes:** `cd /Users/leetodd/Desktop/Projects/zula-openhouse && python3 -m pytest server/tests/ -v`. Paste full output.
13. ☐ **[E] Frontend build passes:** paste `npm run build` output.
14. ☐ **[E] Memory-leak smoke test** — open Confirmation.jsx in Chrome DevTools, note memory usage, let it poll for 2 minutes, navigate away, return, confirm memory doesn't climb unbounded. Report result.
15. ☐ No new backend routes added. This task is frontend-only unless diagnosis in item 8 reveals a genuine API gap.

If any of items 1–15 are not done, you are not done.

---

## Project-Specific Gotchas

| Gotcha | Correct | CC Will Do Instead |
|--------|---------|-------------------|
| Database layer | Raw sqlite3 | Assume SQLAlchemy |
| Test run | `cd project root && python3 -m pytest server/tests/ -v` | Wrong dir, pytest alone |
| Flask port | 8002 | 8001, 5000, 8000 |
| Frontend build output | `server/static/` | `client/dist/` |
| Confirmed paths | `client/src/pages/Confirmation.jsx`, `client/src/pages/QueueBoard.jsx`, `client/src/pages/AdminDashboard.jsx` | Invent other component paths |
| Backend route files | `server/routes/guest_status.py`, `server/routes/admin_queue.py` — likely home of the endpoints this task uses | Invent paths or create new endpoints unnecessarily |
| Field names | Use exactly what curl returns — `position_in_queue`, `waited_minutes`, `queue`, `status` | Invent camelCase (`positionInQueue`), shorten (`pos`), or guess (`queueItems`) |
| Polling interval refs | `setInterval`'s return value must be cleared on unmount AND on visibility change — use a ref (`useRef`) to hold the interval ID | Use state for the interval ID — causes re-renders, stale closures |
| Visibility API event | `visibilitychange` on `document`, not `window` | Register on `window` — silently never fires |
| First fetch on mount | Fire an immediate fetch BEFORE the first `setInterval` tick so users don't wait 3–5s to see anything | Wait for the first interval tick — page looks broken on load |

---

## TASK 1: Build the `usePolling` hook

### File: `client/src/hooks/usePolling.js` (new file)

```js
import { useEffect, useRef } from 'react';

/**
 * Polls a given async function at a fixed interval.
 * - Fires an immediate fetch on mount (no waiting for the first tick).
 * - Pauses polling when the tab is hidden (document.visibilityState).
 * - Resumes polling with an immediate fetch when tab becomes visible.
 * - Cleans up interval + event listener on unmount.
 *
 * @param {() => Promise<void>} fetchFn - async function that performs the fetch and updates state
 * @param {number} intervalMs - polling interval in milliseconds
 * @param {Array} deps - dependency array; hook re-subscribes when deps change
 * @param {boolean} enabled - if false, polling is disabled entirely (default true)
 */
export default function usePolling(fetchFn, intervalMs, deps = [], enabled = true) {
  const intervalRef = useRef(null);
  const fetchFnRef = useRef(fetchFn);

  // Keep the latest fetchFn in a ref so the interval callback always calls the current one
  // without forcing a re-subscribe on every parent render.
  useEffect(() => {
    fetchFnRef.current = fetchFn;
  }, [fetchFn]);

  useEffect(() => {
    if (!enabled) return undefined;

    const runFetch = () => {
      fetchFnRef.current().catch(() => {
        // Swallow transient errors — next tick will retry.
      });
    };

    const start = () => {
      if (intervalRef.current !== null) return; // already running
      runFetch(); // immediate
      intervalRef.current = setInterval(runFetch, intervalMs);
    };

    const stop = () => {
      if (intervalRef.current !== null) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };

    const handleVisibility = () => {
      if (document.visibilityState === 'visible') {
        start();
      } else {
        stop();
      }
    };

    if (document.visibilityState === 'visible') {
      start();
    }

    document.addEventListener('visibilitychange', handleVisibility);

    return () => {
      stop();
      document.removeEventListener('visibilitychange', handleVisibility);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [intervalMs, enabled, ...deps]);
}
```

Keep the file to this hook only — don't add other hooks, don't add helpers. Default export.

---

## TASK 2: Wire polling into Confirmation.jsx

### 2.1 Confirm the endpoint

Inspect `server/routes/guest_status.py` (or grep for the guest status endpoint). It likely exposes `GET /api/queue/status/{guest_id}`. Run curl against it with a real guest_id from your local dev DB:

```bash
curl http://localhost:8002/api/queue/status/1
```

Paste the response body in your completion report. Use the field names from that response — not the names from the design doc, not the names from prior prompts.

### 2.2 Hook it into Confirmation.jsx

```jsx
import { useState, useCallback } from 'react';
import usePolling from '../hooks/usePolling';

export default function Confirmation() {
  // ... existing guest state from router state ...
  const guestId = guest?.id;

  const [queueState, setQueueState] = useState(guest?.queue || []);

  const fetchStatus = useCallback(async () => {
    if (!guestId) return;
    const resp = await fetch(`/api/queue/status/${guestId}`);
    if (!resp.ok) return;
    const data = await resp.json();
    setQueueState(data.queue); // or whatever field name contains the array
  }, [guestId]);

  usePolling(fetchStatus, 5000, [guestId], Boolean(guestId));

  // render queueState instead of the static list from registration response
}
```

Field name `queue` vs `queue_entries` vs something else — use the curl output to pick.

### 2.3 Status-specific rendering

For each entry in the polled queue state, render based on `entry.status`:

| status | Render |
|--------|--------|
| `WAITING` | Row showing `{station_name}` on left, `{ordinal(position_in_queue)} • ~{waited_minutes} min` on right. Existing style. |
| `CALLED` | Prominent full-width banner. Background: `bg-zula-merlot` or `bg-zula-teal` (pick based on existing prominence hierarchy — whichever is louder). Text color: white. Text: `YOU'RE UP — HEAD TO {station_name}` in larger font size (e.g., `text-2xl`). Optional: simple animated pulse via Tailwind's `animate-pulse` on the banner. |
| `IN_DEMO` | Row styled muted. Text: `{station_name} — In your demo now` |
| `COMPLETED` | Row styled muted with strikethrough OR a checkmark prefix. Text: `{station_name} ✓ Demo complete` |
| `ON_HOLD` | Render identically to `WAITING`. Do NOT expose ON_HOLD as a user-visible state — it's an internal queue mechanic. |
| `NO_SHOW` | Do not render this row at all (`return null` in the map). |

### 2.4 Visual spec for CALLED (detailed)

Because this is the single most important UI change of the task, get it right. The CALLED state should:

- Take up the full width of the demo list (break out of the rowed list styling if needed)
- Use a color that is NOT used elsewhere in the list (reserve one brand color for "this is the alert")
- Have at least 2x the vertical padding of a WAITING row
- Use text large enough to be readable at arm's length on a phone (minimum `text-2xl`, ideally `text-3xl`)
- Include the station name as the call-to-action target — the guest needs to know WHERE to go, not just that something happened

Spec:

```jsx
{entry.status === 'CALLED' && (
  <div className="bg-zula-merlot text-white rounded-xl p-6 my-3 text-center animate-pulse">
    <div className="text-sm font-medium uppercase tracking-wide opacity-90">You're up!</div>
    <div className="text-3xl font-display mt-2">
      Head to {entry.station_name}
    </div>
  </div>
)}
```

Adapt the Zula brand tokens (`bg-zula-merlot`, `font-display`) to match what's actually in `tailwind.config.js` for this project — grep the config to confirm.

### 2.5 No backwards compatibility concern

Registration response already includes queue data (used for the initial render of the confirmation screen). Continue using that for the initial render, then let polling take over. The transition from initial-state to first-poll should be invisible.

---

## TASK 3: Wire polling into the admin queue view

### 3.1 Identify the admin queue component

Lee specifically described "the admin page, the badges on the pills for the different demo stations." This is most likely `client/src/pages/QueueBoard.jsx` (the operational station-facing view), not `AdminDashboard.jsx` (the configuration-facing view). Open both. Whichever one renders the station pills with badges is the target.

If the station pills appear in BOTH, wire polling into both. Use the same `usePolling` hook.

### 3.2 Confirm the endpoint

Inspect `server/routes/admin_queue.py`. Find the GET endpoint that returns full queue state across stations. Curl it (may require admin PIN header):

```bash
curl -H "X-Admin-PIN: 9852" http://localhost:8002/api/admin/queue/status
```

Paste the response. Use these field names.

### 3.3 Hook it in

```jsx
import usePolling from '../hooks/usePolling';

// inside the component:
const [queueData, setQueueData] = useState(null);

const fetchQueue = useCallback(async () => {
  const resp = await fetch('/api/admin/queue/status', {
    headers: { 'X-Admin-PIN': adminPin }
  });
  if (!resp.ok) return;
  setQueueData(await resp.json());
}, [adminPin]);

usePolling(fetchQueue, 3000, [adminPin]);
```

Render from `queueData`. The existing pill-rendering code should already use state-derived data — just make sure it reads from the polled state, not from a one-shot load.

### 3.4 Optimistic update decision (from completion gate item 9)

Look at the response shape of `POST /api/admin/queue/{id}/next` (or whatever the "next" endpoint is). If it returns cascade-affected state for multiple stations in the same response:

- Apply that response to local state immediately, so admin's own clicks feel instant.
- Polling still runs and will correct any drift.

If it only returns the one station's updated state (or just success/failure):

- Skip optimistic updates. 3s polling covers it. Note in your completion report.

**Do not invent an optimistic layer** that requires multiple API calls or stitching together responses. The win isn't worth the complexity 8 days from an event.

---

## Testing

This task is hard to unit test well — polling behavior is inherently time-dependent and test infrastructure for `setInterval` is brittle. Do the minimum:

- If the frontend has a Vitest + RTL setup, write one test that renders `<Confirmation>` with a mock queue in the CALLED state and asserts the "YOU'RE UP" banner renders with the station name. Skip tests for the polling interval itself.
- If no frontend test setup exists, skip and note in the completion report.
- Backend tests: no new tests needed — no new endpoints.

Manual verification is the real test, and it's captured in completion gate items 2, 4, 6, 11, 14.

---

## Known CC Deviation Risks

1. **Registering `visibilitychange` on `window` instead of `document`** — silently never fires. Document, not window.
2. **Using state instead of useRef for the interval ID** — causes stale closures where the interval runs but references old state. Use `useRef`.
3. **Skipping the immediate fetch on mount** — component renders, then waits 5 seconds before showing real data. Looks like it's broken.
4. **Treating ON_HOLD as a guest-facing state** — it's an internal mechanic. Render it the same as WAITING. The guest should never see the word "hold" anywhere.
5. **Adding a manual refresh button "just in case"** — don't. Polling is the feature. A refresh button implies the auto-refresh is unreliable.
6. **Over-engineering optimistic updates** — if the existing endpoint doesn't already return multi-station state, polling alone is correct. Do not create new endpoints.
7. **Inventing field names** — `queuePosition` vs `position_in_queue`, `waitMinutes` vs `waited_minutes`. Use the curl output.

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate. For each item:

1. Confirm by running the app locally and observing the network tab.
2. Confirm the CALLED state is visually unmissable — if it looks like a minor style change, it's not loud enough.
3. Confirm polling stops when you navigate away from each page (no memory leak).
4. Confirm polling pauses when the tab is hidden (switch tabs, look at network panel, no requests).

Your completion report must include:
1. Diagnosis: which endpoints the two views now call, and their response shapes (curl output).
2. Whether optimistic updates were added, and why/why not (the decision from gate item 9).
3. Full pytest output.
4. `npm run build` output.
5. The memory-leak smoke test result.
6. A screenshot or description of the CALLED state on the confirmation screen.
