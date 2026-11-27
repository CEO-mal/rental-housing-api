// Thin client for the Rental Housing API: JSON, JWT tokens, automatic token refresh, unified errors.

const API_URL = '/api';
const STORAGE_KEY = 'rosarent.session';

// --- Session (tokens + current user) ----------------------------------------
// Stored in localStorage so a page reload keeps the user logged in.

function readSession() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || null;
  } catch {
    return null;
  }
}

function writeSession(session) {
  try {
    if (session) localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    else localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* private mode: session lives only until reload */
  }
  memorySession = session;
  window.dispatchEvent(new Event('session-changed'));
}

let memorySession = readSession();

export const session = {
  get user() { return memorySession?.user || null; },
  get access() { return memorySession?.access || null; },
  get refresh() { return memorySession?.refresh || null; },
  get isLandlord() { return this.user?.role === 'landlord'; },
  get isTenant() { return this.user?.role === 'tenant'; },
  save(data) { writeSession({ ...memorySession, ...data }); },
  clear() { writeSession(null); },
};

// --- Errors -------------------------------------------------------------------
// The API always answers errors as {"error": {"code", "message", "details"?}}.

export class ApiError extends Error {
  constructor(status, body) {
    const error = body?.error || {};
    super(error.message || `Request failed (${status})`);
    this.status = status;
    this.code = error.code || 'error';
    this.details = error.details || null;
  }

  /** Human-readable text including field errors: "check_out: Check-out must be after check-in." */
  get fullMessage() {
    if (!this.details) return this.message;
    const lines = Object.entries(this.details).map(([field, messages]) => {
      const text = Array.isArray(messages) ? messages.join(' ') : String(messages);
      return field === 'non_field_errors' ? text : `${field}: ${text}`;
    });
    return lines.join('\n');
  }
}

// --- Requests -----------------------------------------------------------------

function buildUrl(path, params) {
  const url = new URL(API_URL + path, window.location.origin);
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') return;
    if (Array.isArray(value)) value.forEach((item) => url.searchParams.append(key, item));
    else url.searchParams.set(key, value);
  });
  return url;
}

async function refreshAccessToken() {
  if (!session.refresh) return false;
  const response = await fetch(buildUrl('/auth/refresh/'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: session.refresh }),
  });
  if (!response.ok) {
    session.clear();
    return false;
  }
  const tokens = await response.json();
  session.save({ access: tokens.access, refresh: tokens.refresh || session.refresh });
  return true;
}

export async function api(path, { method = 'GET', body, params } = {}, retried = false) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (session.access) headers.Authorization = `Bearer ${session.access}`;

  const response = await fetch(buildUrl(path, params), {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  // Access token lives 30 minutes: refresh it once and repeat the request.
  if (response.status === 401 && session.refresh && !retried) {
    if (await refreshAccessToken()) return api(path, { method, body, params }, true);
  }

  if (response.status === 204 || response.status === 205) return null;

  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

// --- Auth helpers ---------------------------------------------------------------

export async function login(email, password) {
  const tokens = await api('/auth/login/', { method: 'POST', body: { email, password } });
  session.save({ access: tokens.access, refresh: tokens.refresh });
  const user = await api('/auth/me/');
  session.save({ user });
  return user;
}

export async function logout() {
  try {
    if (session.refresh) await api('/auth/logout/', { method: 'POST', body: { refresh: session.refresh } });
  } finally {
    session.clear();
  }
}
