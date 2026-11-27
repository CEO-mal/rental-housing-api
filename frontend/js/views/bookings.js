// Tenant: own bookings by scope, cancel, link to review.

import { api, session } from '../api.js';
import { navigate } from '../router.js';
import { date, esc, price, showError, statusBadge, toast, withBusy } from '../ui.js';

const SCOPES = [
  ['active', 'Active'],
  ['completed', 'Completed'],
  ['cancelled', 'Cancelled'],
  ['all', 'All'],
];

export function bookingRow(booking, actions = '') {
  return `
    <div class="card booking-row">
      <div>
        <a class="booking-title" href="#/listings/${booking.listing.id}">${esc(booking.listing.title)}</a>
        <div class="muted">📍 ${esc(booking.listing.city)} · ${date(booking.check_in)} → ${date(booking.check_out)}
          · ${booking.nights} ${booking.nights === 1 ? 'night' : 'nights'}</div>
        ${booking.tenant && session.isLandlord ? `<div class="muted">Guest: ${esc(booking.tenant.name)}</div>` : ''}
      </div>
      <div class="booking-side">
        ${statusBadge(booking)}
        <div class="booking-sum">${price(booking.total_price)}</div>
        <div class="actions">${actions}</div>
      </div>
    </div>`;
}

export async function bookingsView(container, _params, query) {
  if (!session.isTenant) {
    navigate('/login?next=/bookings');
    return;
  }
  const scope = query.get('scope') || 'active';

  container.innerHTML = `
    <h1>My bookings 🧳</h1>
    <nav class="tabs">
      ${SCOPES.map(([value, label]) => `
        <a class="tab ${value === scope ? 'active' : ''}" href="#/bookings?scope=${value}">${label}</a>`).join('')}
    </nav>
    <div id="bookings"><div class="loader">Loading…</div></div>`;

  const box = container.querySelector('#bookings');
  try {
    const data = await api('/bookings/', { params: { scope, page_size: 50 } });
    if (!data.results.length) {
      box.innerHTML = '<div class="empty card">No bookings here yet. <a href="#/">Find a place →</a></div>';
      return;
    }
    box.innerHTML = data.results.map((booking) => {
      const canCancel = !booking.is_completed && ['pending', 'confirmed'].includes(booking.status);
      const actions = [
        canCancel ? `<button class="btn btn-small btn-ghost" data-cancel="${booking.id}">Cancel</button>` : '',
        booking.is_completed
          ? `<a class="btn btn-small btn-primary" href="#/listings/${booking.listing.id}">Write a review</a>` : '',
      ].join('');
      return bookingRow(booking, actions);
    }).join('');

    box.querySelectorAll('[data-cancel]').forEach((button) => {
      button.addEventListener('click', () => withBusy(button, async () => {
        if (!window.confirm('Cancel this booking?')) return;
        try {
          await api(`/bookings/${button.dataset.cancel}/cancel/`, { method: 'POST' });
          toast('Booking cancelled');
          bookingsView(container, _params, query);
        } catch (error) {
          showError(error);
        }
      }));
    });
  } catch (error) {
    showError(error);
  }
}
