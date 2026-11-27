// Small UI helpers: safe HTML, formatting, toasts.

/** Escapes text before putting it into HTML — protects from XSS in titles, reviews, names. */
export function esc(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export const PROPERTY_TYPES = {
  apartment: { label: 'Apartment', emoji: '🏢' },
  house: { label: 'House', emoji: '🏡' },
  studio: { label: 'Studio', emoji: '🛋️' },
  room: { label: 'Room', emoji: '🛏️' },
  loft: { label: 'Loft', emoji: '🏙️' },
};

export const STATUS_LABELS = {
  pending: 'Waiting for confirmation',
  confirmed: 'Confirmed',
  rejected: 'Rejected',
  cancelled: 'Cancelled',
};

export function typeLabel(type) {
  return PROPERTY_TYPES[type]?.label || type;
}

export function typeEmoji(type) {
  return PROPERTY_TYPES[type]?.emoji || '🏠';
}

const euro = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' });

export function price(value) {
  return euro.format(Number(value));
}

export function rooms(value) {
  const number = Number(value);
  return `${number.toLocaleString('de-DE')} ${number === 1 ? 'room' : 'rooms'}`;
}

export function date(value) {
  return new Date(value).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}

export function isoDate(daysFromToday = 0) {
  const d = new Date();
  d.setDate(d.getDate() + daysFromToday);
  return d.toISOString().slice(0, 10);
}

export function stars(rating) {
  if (rating === null || rating === undefined) return '<span class="muted">No reviews yet</span>';
  const full = Math.round(Number(rating));
  return `<span class="stars" title="${esc(rating)} of 5">${'★'.repeat(full)}${'☆'.repeat(5 - full)}</span>`;
}

export function statusBadge(booking) {
  const label = booking.is_completed ? 'Completed' : STATUS_LABELS[booking.status] || booking.status;
  const css = booking.is_completed ? 'completed' : booking.status;
  return `<span class="badge badge-${esc(css)}">${esc(label)}</span>`;
}

// --- Toasts ---------------------------------------------------------------------

export function toast(message, type = 'success') {
  const box = document.getElementById('toasts');
  const item = document.createElement('div');
  item.className = `toast toast-${type}`;
  item.textContent = message;
  box.appendChild(item);
  setTimeout(() => item.classList.add('hide'), 3500);
  setTimeout(() => item.remove(), 4000);
}

export function showError(error) {
  toast(error.fullMessage || error.message || 'Something went wrong', 'error');
}

/** Disables a button while an async action runs. */
export async function withBusy(button, action) {
  button.disabled = true;
  try {
    return await action();
  } finally {
    button.disabled = false;
  }
}
