// API helper with admin PIN injection
let adminPin = sessionStorage.getItem('adminPin');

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
