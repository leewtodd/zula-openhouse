# Open House App — Phase 2: Frontend

**Project:** Zula Open House Event App
**Stack:** React 18 + Vite + Tailwind CSS
**Backend:** Phase 1 Flask API running on port 8002 (already built and tested)
**Reference Design:** `OPENHOUSE_APP_DESIGN.md` in Claude project memory

The backend is complete. This phase builds the entire React frontend. Every API endpoint referenced here is implemented and tested. Do not modify any backend code.

---

## ⛔ COMPLETION GATE — Read This First

This task is not complete until EVERY item below is implemented and verified.

1. ☐ `client/package.json` exists with dependencies: react, react-dom, react-router-dom, tailwindcss, postcss, autoprefixer, @vitejs/plugin-react, vite
2. ☐ `client/vite.config.js` exists with React plugin, dev server proxy to `http://localhost:8002/api`, and build output to `../server/static`
3. ☐ `client/tailwind.config.js` exists with Zula brand colors (teal, ink, ivory, merlot) as custom color extensions and `content` pointing to `./src/**/*.{js,jsx}`
4. ☐ `client/src/index.css` exists with Tailwind `@tailwind base; @tailwind components; @tailwind utilities;` directives
5. ☐ `client/src/api.js` exists and exports: `api` object with `get(url)`, `post(url, body)`, `put(url, body)`, `del(url)` methods. All methods prepend `/api`. Admin methods inject `X-Admin-Pin` header from stored PIN. Handles JSON parsing and error extraction.
6. ☐ `client/src/context/AdminContext.jsx` exists and provides `pin`, `setPin`, `isAuthenticated`, and `logout` via React Context. PIN stored in React state only (not localStorage).
7. ☐ `client/src/components/PinGate.jsx` exists. Renders a centered PIN entry form (4-digit input, submit button). On submit, calls `GET /api/admin/stations` with the entered PIN to validate. If 200, stores PIN in context and renders children. If 401, shows error "Invalid PIN — try again." Visible text: heading "Staff Login", subtext "Enter the admin PIN to continue."
8. ☐ `client/src/components/Toast.jsx` exists. Provides a toast notification system — `useToast()` hook returns `{showToast(message, type)}` where type is `success`, `error`, or `info`. Toasts auto-dismiss after 4 seconds. Position: top-center on mobile, top-right on desktop.
9. ☐ `client/src/App.jsx` exists with React Router routes: `/` → Registration, `/admin` → PinGate wrapping admin layout, `/admin/queue` → QueueBoard, `/admin/dashboard` → AdminDashboard. Admin routes nested under a layout with a top nav bar containing "Queue Board" and "Dashboard" links plus a "Logout" button.
10. ☐ **Registration Step 1 (Contact Info)** renders at `/` with: Zula logo (text-based "ZULA" in brand font or Tailwind equivalent), heading "Welcome to Zula's Open House!", subtext "Register below — you're automatically entered to win!", fields for First Name (`autoComplete="given-name"`), Last Name (`autoComplete="family-name"`), Email (`autoComplete="email"`), Phone (`autoComplete="tel"`, labeled "Phone (optional)"), "How did you hear about us?" dropdown with options: Friend/Family, Social Media, Google, Drove By, I'm a Zula Client, Other. Checkbox: "I agree to receive occasional emails from Zula Modern Med Spa. Unsubscribe anytime." Button: "Next →". Client-side validation shows inline error messages below each field. Button disabled until required fields valid.
11. ☐ **Registration Step 2 (Interests)** renders after Step 1 with: heading "What brings you in today?", subtext "Tap everything that interests you. We'll get you in line for available demos.", grid of interest tiles (2 columns on mobile, 3 on tablet+). Each tile shows: interest label (bold), description (smaller text), and a "Demo today!" badge (teal pill) if `has_demo=true`. Selected tiles have teal border and light teal background. Unselected tiles have gray border. Button: "I'm All Set!". Interests loaded from `GET /api/interests` on mount.
12. ☐ **Registration Confirmation** renders after successful submission with: heading "You're in, [First Name]!", subtext "You're entered to win! Here's where you stand:", list of demo queues showing station name, position ("You're #3 in line"), and estimated wait ("~30 min wait"). If no demos: "Explore the spa and enjoy the event! We'll be in touch." Polls `GET /api/queue/status/{guest_id}` every 15 seconds to refresh positions. No back button — page is a dead end.
13. ☐ **Registration error handling**: duplicate email shows a friendly message "You're already registered! Please check in with a staff member if you need to make changes." (not a raw error). Server validation errors display under the relevant fields. Network errors show a toast "Something went wrong — please try again."
14. ☐ **Queue Board** renders at `/admin/queue` with: station selector across the top (horizontal scrollable tabs on mobile, row of buttons on desktop), each showing station name and active queue count badge. Below the selector, the selected station's queue view shows:
    - **Status banner**: If someone is IN_DEMO: teal banner "Currently demoing: [Name] — [X] min elapsed". If someone is CALLED: amber banner "[Name] has been called". If neither: gray banner "Ready for next guest".
    - **Action buttons** (contextual):
      - When IN_DEMO with WAITING entries: single "Next" button (teal, full-width on mobile) — label: "Complete & Call Next"
      - When IN_DEMO with NO waiting entries: single button labeled "Finish Demo" (teal)
      - When CALLED: two buttons side by side — "Start Demo" (teal) and "No Show" (red outline)
      - When idle (no IN_DEMO, no CALLED): single "Call Next" button (teal) — or disabled "No One Waiting" if queue empty
    - **Queue list**: ordered entries, each showing: guest name, position number, time waited ("12 min ago"). ON_HOLD entries styled with gray text and italic, showing reason "In demo at [station]". COMPLETED and NO_SHOW entries NOT shown.
    - Polls `GET /api/admin/queue/{station_id}` every 5 seconds.
15. ☐ **Queue Board action handlers**: "Next" / "Complete & Call Next" / "Finish Demo" all call `POST /api/admin/queue/{station_id}/next`. "Start Demo" calls `POST /api/admin/queue/entry/{entry_id}/status` with `new_status: "IN_DEMO"`. "No Show" calls same endpoint with `new_status: "NO_SHOW"`. On 409 (CALLED guard), show toast with the server's error message. All actions show a brief loading state and refresh the queue on completion.
16. ☐ **Queue Board confirmation for Next**: When someone is IN_DEMO, tapping "Complete & Call Next" shows a brief confirmation: "Complete [Name]'s demo and call next guest?" with Confirm/Cancel buttons. This prevents accidental completion. When no one is IN_DEMO (first call of the day), "Call Next" fires immediately with no confirmation.
17. ☐ **Admin Dashboard** renders at `/admin/dashboard` with four collapsible panels (all expanded by default):
    - **Stats Panel**: Total registrations (large number), demos completed, registration counts by interest (horizontal bar chart or simple list with counts), registration counts by referral source, queue depths per station. Data from `GET /api/admin/stats`.
    - **Guest Management Panel**: Search input ("Search by name or email..."), results list showing guest name, email, phone, registration time, interest count, demos completed/pending. Each row has an "Edit" button opening an inline edit form (first_name, last_name, email, phone — save/cancel buttons). "Add to Queue" button on each row opens a dropdown of available stations. "Register Guest" button at top opens the manual registration form (same fields as public registration).
    - **Interest Management Panel**: List of interest categories with label, description, linked station (or "No demo"), display_order. Each row has Edit and Delete buttons. Edit opens inline form (label, description, station dropdown, display_order). Delete shows confirmation "Delete [label]? Guest selections will be retained for export." "Add Interest" button at top.
    - **Station Management Panel**: List of stations with name, description, estimated_demo_minutes, active/inactive toggle, display_order. Each row has Edit and Delete buttons. Edit opens inline form. Delete blocked with message if active queue entries exist. "Add Station" button at top.
18. ☐ **Admin Dashboard — CSV Export**: "Export Guest Data" button in the Stats panel or as a floating action. Calls `GET /api/admin/export`, receives CSV, triggers browser download as `openhouse_guests_YYYY-MM-DD.csv`.
19. ☐ **Admin Dashboard — Manual Registration**: "Register Guest" button opens a modal or slide-over panel with the same form fields as public registration Step 1 + Step 2 (contact info + interest tiles). Submits to `POST /api/admin/guests`. On success, shows toast "Guest registered successfully" and closes the form.
20. ☐ **Mobile-first responsive design**: All screens tested at 375px (iPhone SE), 768px (iPad), and 1024px+ (laptop). Specific breakpoint behaviors:
    - Registration: single column at all sizes, max-width 480px centered on desktop
    - Interest tiles: 2 columns on mobile (≤640px), 3 columns on tablet+ (≥641px)
    - Queue Board: full-width single column. Station tabs scroll horizontally on mobile. Action buttons full-width on mobile, auto-width on desktop.
    - Admin Dashboard: single column with collapsible panels on mobile/tablet. Two-column layout on desktop (≥1024px) with Stats + Guests on left, Interests + Stations on right.
21. ☐ **Zula brand styling applied**: Background: ivory `#F9F3ED` for guest-facing pages. Teal `#023F39` for primary buttons, selected tile borders, status banners. Ink `#0D1419` for headings and body text. Merlot `#4C0220` for destructive actions (delete, no-show). Admin pages use white background with ink text. All buttons have rounded corners (`rounded-lg`), adequate tap targets (min 44px height on mobile), and visible focus states.
22. ☐ `client/src/main.jsx` exists, renders `<App />` wrapped in `BrowserRouter` and `AdminProvider` and `ToastProvider`.
23. ☐ Frontend builds without errors: `cd client && npm run build` completes with zero errors and outputs to `../server/static/`.
24. ☐ Dev server starts: `cd client && npm run dev` starts Vite on port 5173 (or next available) with working proxy to backend on 8002.
25. ☐ All guest registration flows work end-to-end: register → see confirmation → queue positions update on poll.
26. ☐ All queue board flows work end-to-end: call next → start demo → see ON_HOLD cascade → complete & call next → see cascade release.
27. ☐ Admin dashboard CRUD works: create/edit/delete interests and stations, search/edit guests, manual registration, CSV export downloads a file.

If any of items 1–27 are not done, you are not done.

---

## Project Structure

All frontend code goes in the `client/` directory within the existing project:

```
zula-openhouse/
├── server/           ← Phase 1 (already built, do not modify)
│   └── static/       ← Vite build output target
├── client/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css
│       ├── api.js
│       ├── context/
│       │   ├── AdminContext.jsx
│       │   └── ToastContext.jsx
│       ├── components/
│       │   ├── PinGate.jsx
│       │   ├── Toast.jsx
│       │   ├── LoadingSpinner.jsx
│       │   ├── ConfirmDialog.jsx
│       │   └── AdminLayout.jsx
│       └── pages/
│           ├── Registration.jsx
│           ├── QueueBoard.jsx
│           └── AdminDashboard.jsx
```

---

## TASK 1: Project Setup + Shared Infrastructure

### 1A: Package Configuration

**`client/package.json`:**
```json
{
  "name": "zula-openhouse-client",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "react-router-dom": "^6.22.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.2.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0",
    "tailwindcss": "^3.4.0",
    "vite": "^5.4.0"
  }
}
```

**`client/vite.config.js`:**
```javascript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8002',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: '../server/static',
    emptyOutDir: true,
  },
});
```

**`client/tailwind.config.js`:**
```javascript
/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        teal: {
          DEFAULT: '#023F39',
          light: '#E6F0EF',    // light teal for selected tile backgrounds
          mid: '#035E55',      // hover state
        },
        ink: {
          DEFAULT: '#0D1419',
          light: '#4A5568',    // secondary text
        },
        ivory: {
          DEFAULT: '#F9F3ED',
          dark: '#F0E8DF',     // slightly darker for borders/dividers
        },
        merlot: {
          DEFAULT: '#4C0220',
          light: '#FDF2F4',    // light merlot background for destructive states
        },
      },
      fontFamily: {
        display: ['"Josefin Sans"', 'sans-serif'],  // closest Google Font to IvyMode
        body: ['"Inter"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
```

**`client/postcss.config.js`:**
```javascript
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
};
```

**`client/index.html`:**
```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
    <title>Zula Open House</title>
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Josefin+Sans:wght@300;400;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet" />
  </head>
  <body class="bg-ivory text-ink font-body">
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

Note: `maximum-scale=1.0, user-scalable=no` prevents iOS Safari from zooming on form focus — important for the registration flow feeling native.

**`client/src/index.css`:**
```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  html {
    -webkit-tap-highlight-color: transparent;
  }
  input, select, textarea {
    @apply text-base; /* prevents iOS zoom on focus (must be ≥16px) */
  }
}
```

### 1B: API Helper

**`client/src/api.js`:**

```javascript
// API helper with admin PIN injection
let adminPin = null;

export function setAdminPin(pin) {
  adminPin = pin;
}

export function clearAdminPin() {
  adminPin = null;
}

async function request(method, url, body = null, options = {}) {
  const headers = { 'Content-Type': 'application/json' };

  // Inject admin PIN for admin endpoints
  if (url.startsWith('/api/admin') && adminPin) {
    headers['X-Admin-Pin'] = adminPin;
  }

  // Allow explicit PIN override (for PIN validation)
  if (options.pin) {
    headers['X-Admin-Pin'] = options.pin;
  }

  const config = { method, headers };
  if (body && method !== 'GET') {
    config.body = JSON.stringify(body);
  }

  const response = await fetch(url, config);

  // CSV export returns raw text
  if (response.headers.get('Content-Type')?.includes('text/csv')) {
    const blob = await response.blob();
    return { ok: true, blob, filename: getFilename(response) };
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = data?.error || {};
    throw {
      status: response.status,
      code: error.code || 'UNKNOWN',
      message: error.message || 'Something went wrong.',
      details: error.details || {},
    };
  }

  return data;
}

function getFilename(response) {
  const disposition = response.headers.get('Content-Disposition');
  if (disposition) {
    const match = disposition.match(/filename="?([^";\n]+)"?/);
    if (match) return match[1];
  }
  return `openhouse_guests_${new Date().toISOString().split('T')[0]}.csv`;
}

export const api = {
  get: (url, options) => request('GET', url, null, options),
  post: (url, body, options) => request('POST', url, body, options),
  put: (url, body, options) => request('PUT', url, body, options),
  del: (url, options) => request('DELETE', url, null, options),
};
```

### 1C: Context Providers

**`client/src/context/AdminContext.jsx`:**

```jsx
import { createContext, useContext, useState, useCallback } from 'react';
import { setAdminPin, clearAdminPin } from '../api';

const AdminContext = createContext(null);

export function AdminProvider({ children }) {
  const [pin, setPinState] = useState(null);

  const setPin = useCallback((newPin) => {
    setPinState(newPin);
    setAdminPin(newPin);
  }, []);

  const logout = useCallback(() => {
    setPinState(null);
    clearAdminPin();
  }, []);

  const isAuthenticated = pin !== null;

  return (
    <AdminContext.Provider value={{ pin, setPin, isAuthenticated, logout }}>
      {children}
    </AdminContext.Provider>
  );
}

export function useAdmin() {
  const context = useContext(AdminContext);
  if (!context) throw new Error('useAdmin must be used within AdminProvider');
  return context;
}
```

**`client/src/context/ToastContext.jsx`:**

Provides a `useToast()` hook that returns `showToast(message, type)`.

- `type` is one of: `'success'` (teal background), `'error'` (merlot background), `'info'` (ink background)
- Toasts render as a fixed-position stack at the top of the viewport
- Each toast auto-dismisses after 4 seconds
- Toast has a close button (×)
- Animation: slide down from top, fade out on dismiss
- Position: `top-4 left-1/2 -translate-x-1/2` on mobile, `top-4 right-4` on desktop (sm: breakpoint)
- Max 3 toasts visible at once (oldest dismissed if overflow)

### 1D: Shared Components

**`client/src/components/PinGate.jsx`:**

A wrapper component that gates its children behind PIN authentication.

Visual layout:
- Centered card on ivory background, max-width 360px
- Zula text mark at top: "ZULA" in `font-display tracking-[0.3em] text-2xl font-light text-ink` (letter-spaced, light weight — mimics the IvyMode aesthetic)
- Heading: "Staff Login" — `text-xl font-semibold text-ink`
- Subtext: "Enter the admin PIN to continue." — `text-sm text-ink-light`
- PIN input: `type="password"`, `inputMode="numeric"`, `maxLength="8"`, `autoComplete="off"`, centered text, large font (`text-2xl tracking-widest`), teal bottom border on focus
- Submit button: "Enter" — full-width, teal background, white text, `rounded-lg`, min-height 48px
- Error state: red text below input "Invalid PIN — try again." — clears when user starts typing

On submit:
1. Call `api.get('/api/admin/stations', { pin: enteredPin })`
2. If 200 → call `setPin(enteredPin)` from AdminContext → render children
3. If 401 → show error message, clear input, focus input

**`client/src/components/ConfirmDialog.jsx`:**

A simple modal overlay for confirming destructive or important actions.

Props: `isOpen`, `title`, `message`, `confirmLabel`, `cancelLabel`, `onConfirm`, `onCancel`, `variant` (default or destructive)

Visual layout:
- Semi-transparent black overlay (`bg-black/40`)
- Centered white card, max-width 400px, `rounded-xl`, `shadow-lg`, padding 24px
- Title: `text-lg font-semibold`
- Message: `text-sm text-ink-light`
- Two buttons in a row: Cancel (gray outline) and Confirm (teal for default, merlot for destructive variant)

**`client/src/components/LoadingSpinner.jsx`:**

A simple spinner component. Teal spinning circle, centered in its container. Accept optional `size` prop (sm, md, lg).

**`client/src/components/AdminLayout.jsx`:**

Layout wrapper for admin pages. Contains:
- Top nav bar: white background, subtle bottom border
  - Left: "ZULA" text mark (same style as PinGate) + "Open House Admin" label
  - Center/right: navigation links "Queue Board" and "Dashboard" — active link has teal bottom border
  - Right: "Log Out" button (text button, ink color)
- Content area below nav, full-width with responsive padding (`px-4 sm:px-6 lg:px-8`)
- Max content width: `max-w-7xl mx-auto`

Uses `NavLink` from react-router-dom for active state styling.

### 1E: App Root + Routing

**`client/src/main.jsx`:**
```jsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import { AdminProvider } from './context/AdminContext';
import { ToastProvider } from './context/ToastContext';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <AdminProvider>
          <App />
        </AdminProvider>
      </ToastProvider>
    </BrowserRouter>
  </React.StrictMode>
);
```

**`client/src/App.jsx`:**

```jsx
import { Routes, Route, Navigate } from 'react-router-dom';
import Registration from './pages/Registration';
import QueueBoard from './pages/QueueBoard';
import AdminDashboard from './pages/AdminDashboard';
import PinGate from './components/PinGate';
import AdminLayout from './components/AdminLayout';

export default function App() {
  return (
    <Routes>
      {/* Public: Guest registration */}
      <Route path="/" element={<Registration />} />

      {/* Admin: PIN-protected */}
      <Route path="/admin" element={<PinGate><AdminLayout /></PinGate>}>
        <Route index element={<Navigate to="/admin/queue" replace />} />
        <Route path="queue" element={<QueueBoard />} />
        <Route path="dashboard" element={<AdminDashboard />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
```

AdminLayout uses `<Outlet />` from react-router-dom to render child routes.

---

## TASK 2: Guest Registration Flow

**File: `client/src/pages/Registration.jsx`**

This is a single component managing three internal states: `'contact'`, `'interests'`, `'confirmation'`.

### State Management

```
const [step, setStep] = useState('contact');       // 'contact' | 'interests' | 'confirmation'
const [formData, setFormData] = useState({...});    // contact info fields
const [selectedInterests, setSelectedInterests] = useState([]); // array of interest IDs
const [interests, setInterests] = useState([]);     // from GET /api/interests
const [registrationResult, setRegistrationResult] = useState(null); // from POST /api/register
const [queueStatus, setQueueStatus] = useState(null); // from polling GET /api/queue/status
const [errors, setErrors] = useState({});           // field-level validation errors
const [submitting, setSubmitting] = useState(false); // loading state
```

### Step 1: Contact Info

**Container:** Centered column, max-width 480px, padding 24px. Ivory background. On desktop, add slight card styling (`bg-white rounded-2xl shadow-sm p-8`).

**Elements in order from top to bottom:**

1. **Zula text mark**: "ZULA" — `font-display tracking-[0.3em] text-3xl font-light text-teal text-center` — with "MODERN MEDSPA" below it in `text-[10px] tracking-[0.35em] text-ink-light text-center`
2. **Spacer**: 24px
3. **Heading**: "Welcome to Zula's Open House!" — `text-2xl font-semibold text-ink text-center`
4. **Subtext**: "Register below — you're automatically entered to win!" — `text-sm text-ink-light text-center`
5. **Spacer**: 32px
6. **First Name field**:
   - Label: "First Name" — `text-sm font-medium text-ink`
   - Input: `type="text"`, `autoComplete="given-name"`, `required`
   - Styling: `w-full px-4 py-3 border border-ivory-dark rounded-lg focus:border-teal focus:ring-1 focus:ring-teal outline-none text-base bg-white`
   - Error: red text below if validation fails — `text-sm text-red-600 mt-1`
7. **Last Name field**: Same pattern, `autoComplete="family-name"`
8. **Email field**: Same pattern, `type="email"`, `autoComplete="email"`
9. **Phone field**:
   - Label: "Phone (optional)" — `text-sm font-medium text-ink`
   - Input: `type="tel"`, `autoComplete="tel"`
   - Helper text below input: "We'll only text you if you win the raffle!" — `text-xs text-ink-light`
10. **Referral dropdown**:
    - Label: "How did you hear about us?"
    - Select element with placeholder "Select one..." (value="")
    - Options: "Friend/Family", "Social Media", "Google", "Drove By", "I'm a Zula Client", "Other"
    - Same border/focus styling as text inputs
11. **Consent checkbox**:
    - Checkbox + label in a row: "I agree to receive occasional emails from Zula Modern Med Spa. Unsubscribe anytime."
    - Checkbox: `w-5 h-5 rounded border-gray-300 text-teal focus:ring-teal` (teal when checked)
    - Label: `text-sm text-ink`
    - Error below if not checked on submit: "Please agree to continue."
12. **Spacer**: 24px
13. **Next button**: "Next →" — `w-full py-3.5 bg-teal text-white font-medium rounded-lg text-base hover:bg-teal-mid transition-colors disabled:opacity-50 disabled:cursor-not-allowed`
    - Disabled until: first_name non-empty, last_name non-empty, email non-empty, consent checked
    - On tap: validate all fields client-side. If valid, fetch interests and move to step 2.

**Client-side validation (on "Next →" tap):**
- first_name: required, not empty after trim. Error: "First name is required."
- last_name: required, not empty after trim. Error: "Last name is required."
- email: required, must match `^[^@\s]+@[^@\s]+\.[^@\s]+$`. Error: "Please enter a valid email address."
- phone: if provided, strip non-digits, must be 10-15 chars. Error: "Please enter a valid phone number."
- email_consent: must be true. Error: "Please agree to continue."

### Step 2: Interests

**Container:** Same centered column as Step 1.

**Elements:**

1. **Back arrow**: Top-left, `← Back` text link — returns to Step 1 with form data preserved
2. **Heading**: "What brings you in today?" — `text-2xl font-semibold text-ink text-center`
3. **Subtext**: "Tap everything that interests you. We'll get you in line for available demos." — `text-sm text-ink-light text-center`
4. **Spacer**: 24px
5. **Interest tile grid**: `grid grid-cols-2 sm:grid-cols-3 gap-3`

   **Each tile:**
   - Container: `p-4 rounded-xl border-2 cursor-pointer transition-all duration-150 select-none`
   - Unselected: `border-gray-200 bg-white hover:border-gray-300`
   - Selected: `border-teal bg-teal-light`
   - Content:
     - Interest label: `text-sm font-semibold text-ink` (or `text-teal` when selected)
     - Description: `text-xs text-ink-light mt-1`
     - "Demo today!" badge (only if `has_demo=true`): `inline-block mt-2 px-2 py-0.5 bg-teal text-white text-[10px] font-semibold uppercase tracking-wider rounded-full`
   - On tap: toggle interest ID in `selectedInterests` array
   - Tap target: the entire tile is tappable (not just the text)

6. **Spacer**: 24px
7. **Submit button**: "I'm All Set!" — same styling as "Next →" button. Always enabled (zero interests is valid). Shows loading spinner when submitting.

**On submit:**
1. Set `submitting = true`
2. Build request body: all contact info from formData + `interest_ids: selectedInterests` + `email_consent: true`
3. `POST /api/register`
4. On 201: store response in `registrationResult`, move to `'confirmation'` step
5. On 409 (DUPLICATE_EMAIL): show toast "You're already registered! Please check in with a staff member if you need to make changes." Stay on Step 2 (or go back to Step 1 with the email field highlighted).
6. On 422: parse `details` and set field-level errors, go back to Step 1
7. On network error: show toast "Something went wrong — please try again."
8. Always: set `submitting = false`

### Step 3: Confirmation

**Container:** Same centered column. No card — cleaner for a "done" state.

**Elements:**

1. **Success icon**: A large teal checkmark circle at the top — use an inline SVG, 64px diameter, teal background, white checkmark
2. **Spacer**: 16px
3. **Heading**: "You're in, [First Name]!" — `text-2xl font-semibold text-ink text-center` — use `registrationResult.guest.first_name`
4. **Subtext**: "You're entered to win! Here's where you stand:" — `text-sm text-ink-light text-center`
5. **Spacer**: 24px
6. **Queue cards** (if any demo queues): One card per queue entry. Each card:
   - Container: `bg-white rounded-xl p-4 shadow-sm border border-ivory-dark mb-3`
   - Station name: `text-base font-semibold text-ink`
   - Position: "You're #3 in line" — `text-sm text-teal font-medium`
   - Wait estimate: "~30 min estimated wait" — `text-xs text-ink-light`
   - If status is ON_HOLD: card has amber left border, text: "On hold — you're demoing at another station"
   - If status is CALLED: card has teal left border, animated pulse, text: "You've been called! Head to [station]!"
7. **No-demo message** (if `registrationResult.queue_entries` is empty): "Explore the spa and enjoy the event! We'll be in touch." — `text-base text-ink-light text-center italic`
8. **Raffle note**: "🎉 You're entered in the raffle!" — `text-sm text-teal text-center mt-6`

**Polling:**
- `useEffect` with `setInterval` every 15000ms (15 seconds)
- Call `GET /api/queue/status/{guest_id}` using `registrationResult.guest.id`
- Update `queueStatus` state → re-render queue cards with fresh positions
- Clear interval on unmount
- If fetch fails, silently ignore (don't interrupt the guest's view)

---

## TASK 3: Queue Board

**File: `client/src/pages/QueueBoard.jsx`**

This is the primary staff interaction screen. It must work flawlessly on iPad in landscape and portrait.

### State Management

```
const [stations, setStations] = useState([]);         // from GET /api/admin/stations
const [selectedStationId, setSelectedStationId] = useState(null);
const [queueData, setQueueData] = useState(null);     // from GET /api/admin/queue/{id}
const [loading, setLoading] = useState(false);         // action in progress
const [confirmAction, setConfirmAction] = useState(null); // for ConfirmDialog
```

### Layout

**Station selector (top):**
- Container: `flex gap-2 overflow-x-auto pb-2 px-4 pt-4` — horizontal scroll on mobile, wraps on desktop
- Each tab: `px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors`
  - Unselected: `bg-gray-100 text-ink-light hover:bg-gray-200`
  - Selected: `bg-teal text-white`
  - Badge: queue depth number in a small circle next to station name — `ml-1.5 inline-flex items-center justify-center w-5 h-5 text-xs rounded-full bg-white/20` (on selected) or `bg-gray-200` (on unselected)
- On mount: fetch `GET /api/admin/stations`, select the first active station
- On tab tap: update `selectedStationId`, immediately fetch queue for new station

**Queue view (below selector):**
- Container: `px-4 py-4 max-w-2xl mx-auto` (centered, constrained width even on wide screens)

**Status banner:**
- Full-width rounded bar at top of queue view
- IN_DEMO state:
  - `bg-teal text-white px-4 py-3 rounded-lg`
  - Text: "Currently demoing: **[Name]**" (name in bold) + " — [X] min" (elapsed minutes)
  - Elapsed calculated from: `queueData.current_demo.started_at` vs. now
- CALLED state:
  - `bg-amber-100 text-amber-900 px-4 py-3 rounded-lg border border-amber-200`
  - Text: "**[Name]** has been called" + time since called: "([X] min ago)"
- Idle state:
  - `bg-gray-100 text-ink-light px-4 py-3 rounded-lg`
  - Text: "Ready for next guest"

**Action buttons:**
- Container: `mt-4 flex gap-3`
- All buttons: `py-3 px-6 rounded-lg font-medium text-base transition-colors min-h-[48px]`
- Button states (mutually exclusive based on queue state):

| Queue State | Button(s) Shown | Styling |
|---|---|---|
| IN_DEMO + WAITING entries exist | "Complete & Call Next" | `flex-1 bg-teal text-white hover:bg-teal-mid` |
| IN_DEMO + NO waiting entries | "Finish Demo" | `flex-1 bg-teal text-white hover:bg-teal-mid` |
| CALLED (not yet IN_DEMO) | "Start Demo" + "No Show" | Start: `flex-1 bg-teal text-white`. No Show: `flex-1 border-2 border-merlot text-merlot hover:bg-merlot-light` |
| Idle + WAITING entries exist | "Call Next" | `flex-1 bg-teal text-white hover:bg-teal-mid` |
| Idle + NO waiting entries | "No One Waiting" (disabled) | `flex-1 bg-gray-200 text-gray-400 cursor-not-allowed` |

- "Complete & Call Next" and "Finish Demo" both trigger the confirmation dialog (see Completion Gate item 16)
- "Call Next" (when no one is IN_DEMO) fires immediately — no confirmation needed
- "Start Demo" fires immediately — no confirmation
- "No Show" fires immediately — no confirmation (it's reversible-ish and staff knows what they're doing)

**Queue list:**
- Container: `mt-6 space-y-2`
- Section header: "Waiting" — `text-sm font-semibold text-ink-light uppercase tracking-wider mb-2`
- Each queue entry card:
  - Container: `flex items-center justify-between px-4 py-3 bg-white rounded-lg border border-gray-100`
  - Left side:
    - Position badge: `#3` — `w-8 h-8 rounded-full bg-teal/10 text-teal text-sm font-semibold flex items-center justify-center`
    - Guest name: `ml-3 text-base font-medium text-ink`
  - Right side:
    - Wait time: "12 min" — `text-sm text-ink-light`
  - ON_HOLD variant:
    - Container: `opacity-60 italic`
    - After name: "In demo at HydraFacial" — `text-xs text-ink-light ml-2`
    - No position badge (or grayed out)
- Empty state (no entries): "No one in queue" — centered, `text-ink-light text-sm italic py-8`

**Polling:**
- `useEffect` with `setInterval` every 5000ms (5 seconds)
- Call `GET /api/admin/queue/{selectedStationId}` — update `queueData`
- Also refresh `GET /api/admin/stations` every 5 seconds (for queue depth badges)
- Clear intervals on unmount and when `selectedStationId` changes
- During an action (`loading=true`), skip the poll (don't overwrite optimistic state)

**Action handlers:**

```
"Call Next" / "Complete & Call Next" / "Finish Demo":
  → POST /api/admin/queue/{stationId}/next
  → On 200: showToast based on response:
      If completed && called: "[completed.guest_name] finished, [called.guest_name] called!"
      If completed && !called: "[completed.guest_name] finished. No one else waiting."
      If !completed && called: "[called.guest_name], you're up!"
      If !completed && !called: "Queue is empty."
  → On 409: showToast(error.message, 'error')
  → Refresh queue immediately after action

"Start Demo":
  → POST /api/admin/queue/entry/{entryId}/status  body: {new_status: "IN_DEMO"}
  → On 200: showToast("[name]'s demo is starting", 'success')
      If cascade_effects.length > 0: showToast("[name] also queued for [stations] — held until done", 'info')
  → Refresh queue

"No Show":
  → POST /api/admin/queue/entry/{entryId}/status  body: {new_status: "NO_SHOW"}
  → On 200: showToast("[name] marked as no-show", 'info')
  → Refresh queue
```

---

## TASK 4: Admin Dashboard

**File: `client/src/pages/AdminDashboard.jsx`**

This is the configuration and monitoring screen. It can be implemented as one large component with sub-sections, or broken into sub-components — use your judgment. The key requirement is that every panel described below is present and functional.

### Layout

- Desktop (≥1024px): Two-column grid. Left column: Stats + Guest Management. Right column: Interest Management + Station Management.
- Mobile/tablet (<1024px): Single column, all panels stacked.
- Each panel: `bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6`
- Panel header: `text-lg font-semibold text-ink mb-4` with a collapse/expand chevron on the right
- Panels are collapsible (click header to toggle). All start expanded.

### Stats Panel

**Data source:** `GET /api/admin/stats` — fetch on mount, refresh every 30 seconds.

**Elements:**

1. **Top row — hero numbers**: Two or three large stat cards in a row
   - "Total Guests": large number (`text-4xl font-bold text-teal`) with label below
   - "Demos Completed": large number with label
   - Each card: `bg-gray-50 rounded-xl p-4 text-center flex-1`

2. **Registrations by Interest**: Horizontal bar list
   - Each interest: name on left, count on right, teal bar behind (width proportional to max count)
   - `flex items-center justify-between py-2 border-b border-gray-50`

3. **Registrations by Referral Source**: Same bar list format

4. **Queue Depths**: Simple list — station name + current depth number

5. **Export button**: "Export Guest Data (CSV)" — `inline-flex items-center gap-2 px-4 py-2 bg-teal text-white rounded-lg text-sm font-medium hover:bg-teal-mid`
   - On click: call `api.get('/api/admin/export')` → trigger download from blob
   - Implementation:
     ```javascript
     const { blob, filename } = await api.get('/api/admin/export');
     const url = URL.createObjectURL(blob);
     const a = document.createElement('a');
     a.href = url; a.download = filename; a.click();
     URL.revokeObjectURL(url);
     ```

### Guest Management Panel

**Elements:**

1. **Top bar**: Search input on left, "Register Guest" button on right
   - Search: `w-full sm:w-80 px-4 py-2.5 border border-gray-200 rounded-lg text-sm` — placeholder: "Search by name or email..."
   - Debounce search input by 300ms before calling `GET /api/admin/guests?search={query}`
   - Register Guest button: `px-4 py-2.5 bg-teal text-white rounded-lg text-sm font-medium`

2. **Guest list**: Table on desktop, card list on mobile
   - Desktop table columns: Name, Email, Phone, Registered, Interests, Demos, Actions
   - Mobile cards: Name + email as primary, other fields as secondary rows
   - Each guest row/card:
     - Name: `font-medium`
     - Email: `text-sm text-ink-light`
     - Registered: relative time ("2 hours ago") or timestamp
     - Interests: count badge
     - Demos: "1/3 done" format
     - Actions: "Edit" text button, "Add to Queue" text button

3. **Edit mode** (inline): When "Edit" is tapped, the row/card expands to show editable fields (first_name, last_name, email, phone) with Save and Cancel buttons. On save: `PUT /api/admin/guests/{id}`. On 409: show error "Email already in use." On success: collapse edit mode, refresh list, show toast.

4. **Add to Queue**: When tapped, shows a small dropdown/popover listing available demo stations (those the guest is NOT already queued for). Selecting a station calls `POST /api/admin/guests/{id}/add-to-queue`. On success: toast + refresh. On 409: toast "Already queued for this station."

5. **Manual Registration modal**: "Register Guest" button opens a modal (or full-screen on mobile) with the same fields as the public registration form (contact info + interest tiles). Submit calls `POST /api/admin/guests`. On success: close modal, refresh guest list, show toast "Guest registered." Reuse the contact info form fields from Registration.jsx — extract them into a shared component if practical, or just duplicate the JSX (it's a one-day app, don't over-architect).

### Interest Management Panel

**Elements:**

1. **Interest list**: Ordered by `display_order`
   - Each row: Label | Description | Linked Station (or "No demo") | Display Order | Edit | Delete
   - Mobile: stack as cards

2. **Add Interest button**: Opens inline form at top of list
   - Fields: Label (text input, required), Description (text input, optional), Station (dropdown of all stations + "None" option), Display Order (number input)
   - Save calls `POST /api/admin/interests`
   - Cancel hides the form

3. **Edit**: Same inline form pattern as Add, pre-filled with current values
   - Save calls `PUT /api/admin/interests/{id}`

4. **Delete**: Shows ConfirmDialog: "Delete [label]?" Message: "Guest selections for this interest will be retained for export purposes." Confirm calls `DELETE /api/admin/interests/{id}`. On success: refresh list, show toast.

### Station Management Panel

**Elements:**

1. **Station list**: Ordered by `display_order`
   - Each row: Name | Description | Demo Time (min) | Active (toggle) | Display Order | Edit | Delete
   - Active toggle: `<input type="checkbox" />` styled as a switch — on change, calls `PUT /api/admin/stations/{id}` with `{is_active: newValue}`

2. **Add Station button**: Opens inline form
   - Fields: Name (required), Description (optional), Estimated Demo Minutes (number, 5-60, required), Display Order (number), Active (checkbox, default true)
   - Save calls `POST /api/admin/stations`

3. **Edit**: Same inline form, pre-filled

4. **Delete**: Shows ConfirmDialog. If 409 returned (active queue entries), show toast with server error message instead of deleting.

---

## Start & Verify Protocol

After all implementation is complete:

```bash
# 1. Install frontend dependencies
cd /path/to/zula-openhouse/client
npm install

# 2. Start backend (in a separate terminal)
cd /path/to/zula-openhouse
python3 run.py

# 3. Start frontend dev server
cd /path/to/zula-openhouse/client
npm run dev

# 4. Verify frontend loads
# Open http://localhost:5173/ — should see registration page
# Open http://localhost:5173/admin — should see PIN gate

# 5. Test build
cd /path/to/zula-openhouse/client
npm run build
# Should complete with zero errors, output to ../server/static/

# 6. End-to-end smoke test:
# a. Register a guest at / — fill form, select 2 interests, submit — should see confirmation with queue positions
# b. Go to /admin, enter PIN (1234) — should see queue board
# c. Select a station, tap "Call Next" — should see a guest name
# d. Tap "Start Demo" — should see banner update to "Currently demoing"
# e. Tap "Complete & Call Next" — should see confirmation, then next guest called
# f. Navigate to Dashboard — should see stats, guest list, CRUD panels
# g. Tap "Export Guest Data" — should download a CSV file
```

---

## ⛔ FINAL VERIFICATION

Review the Completion Gate at the top of this document. For each item 1–27:

1. Confirm the file exists on disk
2. Confirm the specified behavior is implemented (not just imported/referenced)
3. For every import in any file, confirm the imported module exists on disk
4. Run `npm run build` from the client directory — must complete with zero errors
5. Visually verify: registration flow works on a phone-width viewport (375px)
6. Visually verify: queue board works on iPad-width viewport (768px)
7. Visually verify: admin dashboard works on laptop-width viewport (1024px+)
8. If anything is missing, implement it now before declaring done

The build passing is ONE line item (item 23). Items 1–22 and 24–27 must also be verified independently.
