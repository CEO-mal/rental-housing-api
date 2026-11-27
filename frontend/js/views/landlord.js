// Landlord dashboard: booking requests (confirm / reject), own listings (create, edit, hide, delete).

import { api, session } from '../api.js';
import { navigate } from '../router.js';
import { PROPERTY_TYPES, esc, showError, toast, withBusy } from '../ui.js';
import { bookingRow } from './bookings.js';
import { listingCard } from './home.js';

function requireLandlord(next) {
  if (session.isLandlord) return true;
  navigate(`/login?next=${next}`);
  return false;
}

export async function landlordView(container, _params, query) {
  if (!requireLandlord('/landlord')) return;
  const status = query.get('status') || 'pending';

  container.innerHTML = `
    <div class="page-head">
      <h1>My dashboard 🔑</h1>
      <a class="btn btn-primary" href="#/landlord/listings/new">+ New listing</a>
    </div>

    <section>
      <h2>Booking requests</h2>
      <nav class="tabs">
        ${[['pending', 'Waiting'], ['confirmed', 'Confirmed'], ['rejected', 'Rejected'], ['cancelled', 'Cancelled']]
          .map(([value, label]) => `
            <a class="tab ${value === status ? 'active' : ''}" href="#/landlord?status=${value}">${label}</a>`).join('')}
      </nav>
      <div id="requests"><div class="loader">Loading…</div></div>
    </section>

    <section>
      <h2>My listings</h2>
      <div class="grid" id="my-listings"><div class="loader">Loading…</div></div>
    </section>`;

  loadRequests(container, status, () => landlordView(container, _params, query));
  loadMyListings(container, () => landlordView(container, _params, query));
}

async function loadRequests(container, status, reload) {
  const box = container.querySelector('#requests');
  try {
    const data = await api('/bookings/requests/', { params: { status, page_size: 50 } });
    if (!data.results.length) {
      box.innerHTML = '<div class="empty card">No requests here.</div>';
      return;
    }
    box.innerHTML = data.results.map((booking) => bookingRow(booking, booking.status === 'pending' ? `
      <button class="btn btn-small btn-primary" data-action="confirm" data-id="${booking.id}">Confirm</button>
      <button class="btn btn-small btn-ghost" data-action="reject" data-id="${booking.id}">Reject</button>` : '',
    )).join('');

    box.querySelectorAll('[data-action]').forEach((button) => {
      button.addEventListener('click', () => withBusy(button, async () => {
        try {
          await api(`/bookings/${button.dataset.id}/${button.dataset.action}/`, { method: 'POST' });
          toast(button.dataset.action === 'confirm' ? 'Booking confirmed 💖' : 'Booking rejected');
          reload();
        } catch (error) {
          showError(error);
        }
      }));
    });
  } catch (error) {
    showError(error);
  }
}

async function loadMyListings(container, reload) {
  const box = container.querySelector('#my-listings');
  try {
    const data = await api('/listings/my/', { params: { page_size: 50 } });
    if (!data.results.length) {
      box.innerHTML = '<div class="empty card">You have no listings yet.</div>';
      return;
    }
    box.innerHTML = data.results.map((listing) => `
      <div class="owner-card">
        ${listingCard(listing)}
        <div class="owner-actions">
          <a class="btn btn-small btn-ghost" href="#/landlord/listings/${listing.id}/edit">Edit</a>
          <button class="btn btn-small btn-ghost" data-toggle="${listing.id}" data-active="${listing.is_active}">
            ${listing.is_active ? 'Hide' : 'Show'}</button>
          <button class="btn btn-small btn-danger" data-delete="${listing.id}">Delete</button>
        </div>
      </div>`).join('');

    box.querySelectorAll('[data-toggle]').forEach((button) => {
      button.addEventListener('click', () => withBusy(button, async () => {
        try {
          const isActive = button.dataset.active !== 'true';
          await api(`/listings/${button.dataset.toggle}/status/`, { method: 'PATCH', body: { is_active: isActive } });
          toast(isActive ? 'Listing is visible again' : 'Listing hidden from search');
          reload();
        } catch (error) {
          showError(error);
        }
      }));
    });

    box.querySelectorAll('[data-delete]').forEach((button) => {
      button.addEventListener('click', () => withBusy(button, async () => {
        if (!window.confirm('Delete this listing for good?')) return;
        try {
          await api(`/listings/${button.dataset.delete}/`, { method: 'DELETE' });
          toast('Listing deleted');
          reload();
        } catch (error) {
          showError(error);
        }
      }));
    });
  } catch (error) {
    showError(error);
  }
}

export async function listingFormView(container, { id }) {
  const isEdit = Boolean(id);
  if (!requireLandlord(isEdit ? `/landlord/listings/${id}/edit` : '/landlord/listings/new')) return;

  let listing = {
    title: '', description: '', city: '', district: '', postal_code: '',
    price: '', rooms: '', property_type: 'apartment',
  };
  if (isEdit) {
    try {
      listing = await api(`/listings/${id}/`);
    } catch (error) {
      showError(error);
      navigate('/landlord');
      return;
    }
  }

  container.innerHTML = `
    <a class="back" href="#/landlord">← Back to dashboard</a>
    <div class="card form-card">
      <h1>${isEdit ? 'Edit listing ✏️' : 'New listing 🌸'}</h1>
      <form class="form" id="listing-form">
        <label>Title<input name="title" required minlength="5" maxlength="200" value="${esc(listing.title)}"></label>
        <label>Description<textarea name="description" rows="4" required maxlength="5000">${esc(listing.description)}</textarea></label>
        <div class="form-row">
          <label>City<input name="city" required value="${esc(listing.city)}"></label>
          <label>District<input name="district" value="${esc(listing.district)}"></label>
          <label>Postal code<input name="postal_code" pattern="\\d{5}" placeholder="10115" value="${esc(listing.postal_code)}"></label>
        </div>
        <div class="form-row">
          <label>Price per night, €<input name="price" type="number" min="1" step="0.01" required value="${esc(listing.price)}"></label>
          <label>Rooms<input name="rooms" type="number" min="0.5" step="0.5" required value="${esc(listing.rooms)}"></label>
          <label>Type
            <select name="property_type">
              ${Object.entries(PROPERTY_TYPES).map(([value, { label, emoji }]) => `
                <option value="${value}" ${listing.property_type === value ? 'selected' : ''}>${emoji} ${label}</option>`).join('')}
            </select>
          </label>
        </div>
        <button class="btn btn-primary" type="submit">${isEdit ? 'Save changes' : 'Publish listing'}</button>
      </form>
    </div>`;

  const form = container.querySelector('#listing-form');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(form));
    await withBusy(form.querySelector('button'), async () => {
      try {
        const saved = await api(isEdit ? `/listings/${id}/` : '/listings/', {
          method: isEdit ? 'PATCH' : 'POST',
          body,
        });
        toast(isEdit ? 'Changes saved' : 'Listing published 🎉');
        navigate(`/listings/${saved.id}`);
      } catch (error) {
        showError(error);
      }
    });
  });
}
