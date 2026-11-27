// Listing page: details, booking form, reviews (list + form).

import { ApiError, api, session } from '../api.js';
import { navigate } from '../router.js';
import { date, esc, isoDate, price, rooms, showError, stars, toast, typeEmoji, typeLabel, withBusy } from '../ui.js';

export async function listingView(container, { id }) {
  container.innerHTML = '<div class="loader">Loading…</div>';

  let listing;
  try {
    listing = await api(`/listings/${id}/`);
  } catch (error) {
    container.innerHTML = `<div class="empty card">${esc(error instanceof ApiError && error.status === 404
      ? 'This listing does not exist or is hidden.' : error.message)}</div>`;
    return;
  }

  const isOwner = session.user?.id === listing.owner.id;

  container.innerHTML = `
    <a class="back" href="#/">← Back to search</a>
    <div class="listing-layout">
      <article class="card listing-main">
        <div class="listing-cover cover-${esc(listing.property_type)}">
          <span class="cover-emoji big">${typeEmoji(listing.property_type)}</span>
        </div>
        <div class="card-body">
          <div class="card-meta">${esc(typeLabel(listing.property_type))} · ${esc(rooms(listing.rooms))}
            ${listing.is_active ? '' : ' · <span class="badge badge-hidden">Hidden</span>'}</div>
          <h1>${esc(listing.title)}</h1>
          <div class="card-location">📍 ${esc(listing.city)}${listing.district ? `, ${esc(listing.district)}` : ''}
            ${listing.postal_code ? ` · ${esc(listing.postal_code)}` : ''}</div>
          <div class="listing-stats">
            <span>${stars(listing.average_rating)} ${listing.average_rating ? esc(listing.average_rating) : ''}</span>
            <span>💬 ${listing.reviews_count} reviews</span>
            <span>👁 ${listing.views_count} views</span>
          </div>
          <p class="description">${esc(listing.description)}</p>
          <div class="muted">Host: ${esc(listing.owner.name)} · listed ${date(listing.created_at)}</div>
        </div>
      </article>

      <aside class="card booking-box">
        <div class="booking-price">${price(listing.price)}<small> / night</small></div>
        <div id="booking-area"></div>
      </aside>
    </div>

    <section class="card reviews">
      <div class="reviews-head">
        <h2>Reviews</h2>
        <select id="review-order">
          <option value="-created_at">Newest</option>
          <option value="-rating">Best rating</option>
          <option value="rating">Lowest rating</option>
        </select>
      </div>
      <div id="review-form-area"></div>
      <div id="reviews-list"><div class="loader">Loading…</div></div>
    </section>`;

  renderBookingArea(container.querySelector('#booking-area'), listing, isOwner);
  renderReviewForm(container, listing);

  const order = container.querySelector('#review-order');
  order.addEventListener('change', () => loadReviews(container, listing.id, order.value));
  loadReviews(container, listing.id, order.value);
}

function renderBookingArea(area, listing, isOwner) {
  if (isOwner) {
    area.innerHTML = `
      <p class="muted">This is your listing.</p>
      <a class="btn btn-primary btn-block" href="#/landlord/listings/${listing.id}/edit">Edit listing</a>
      <a class="btn btn-ghost btn-block" href="#/landlord">My dashboard</a>`;
    return;
  }
  if (!session.user) {
    area.innerHTML = `
      <p class="muted">Log in as a tenant to book this place.</p>
      <a class="btn btn-primary btn-block" href="#/login?next=/listings/${listing.id}">Log in to book</a>`;
    return;
  }
  if (!session.isTenant) {
    area.innerHTML = '<p class="muted">Only tenants can book. You are logged in as a landlord.</p>';
    return;
  }

  area.innerHTML = `
    <form id="booking-form" class="form">
      <label>Check-in<input type="date" name="check_in" min="${isoDate(0)}" value="${isoDate(7)}" required></label>
      <label>Check-out<input type="date" name="check_out" min="${isoDate(1)}" value="${isoDate(10)}" required></label>
      <div class="booking-total" id="booking-total"></div>
      <button class="btn btn-primary btn-block" type="submit">Request booking</button>
      <p class="hint">The host confirms the request. Free cancellation up to 2 days before check-in.</p>
    </form>`;

  const form = area.querySelector('#booking-form');
  const total = area.querySelector('#booking-total');

  // Preview only — the server calculates the real price.
  const updateTotal = () => {
    const nights = Math.round((new Date(form.check_out.value) - new Date(form.check_in.value)) / 86400000);
    total.innerHTML = nights > 0
      ? `${price(listing.price)} × ${nights} ${nights === 1 ? 'night' : 'nights'} = <b>${price(listing.price * nights)}</b>`
      : '<span class="muted">Choose valid dates</span>';
  };
  form.addEventListener('input', updateTotal);
  updateTotal();

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    await withBusy(form.querySelector('button'), async () => {
      try {
        const booking = await api('/bookings/', {
          method: 'POST',
          body: { listing_id: listing.id, check_in: form.check_in.value, check_out: form.check_out.value },
        });
        toast(`Booking requested: ${booking.nights} nights, ${price(booking.total_price)} 🎉`);
        navigate('/bookings');
      } catch (error) {
        showError(error);
      }
    });
  });
}

function renderReviewForm(container, listing) {
  const area = container.querySelector('#review-form-area');
  if (!session.isTenant) return;

  area.innerHTML = `
    <details class="review-form">
      <summary class="btn btn-ghost">✍️ Write a review</summary>
      <form class="form" id="review-form">
        <div class="rating-input">
          ${[5, 4, 3, 2, 1].map((n) => `
            <input type="radio" name="rating" id="star${n}" value="${n}" ${n === 5 ? 'checked' : ''}>
            <label for="star${n}" title="${n}">★</label>`).join('')}
        </div>
        <textarea name="text" rows="3" minlength="10" maxlength="2000" required
          placeholder="How was your stay? (at least 10 characters)"></textarea>
        <button class="btn btn-primary" type="submit">Publish review</button>
        <p class="hint">Reviews are possible after a confirmed stay has ended.</p>
      </form>
    </details>`;

  const form = area.querySelector('#review-form');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    await withBusy(form.querySelector('button'), async () => {
      try {
        await api(`/listings/${listing.id}/reviews/`, {
          method: 'POST',
          body: { rating: Number(form.rating.value), text: form.text.value },
        });
        toast('Thank you for your review 💖');
        form.reset();
        area.querySelector('details').open = false;
        loadReviews(container, listing.id, container.querySelector('#review-order').value);
      } catch (error) {
        showError(error);
      }
    });
  });
}

async function loadReviews(container, listingId, ordering) {
  const list = container.querySelector('#reviews-list');
  try {
    const data = await api(`/listings/${listingId}/reviews/`, { params: { ordering, page_size: 50 } });
    if (!data.results.length) {
      list.innerHTML = '<p class="muted">No reviews yet.</p>';
      return;
    }
    list.innerHTML = `
      <div class="rating-summary">${stars(data.average_rating)} <b>${esc(data.average_rating)}</b>
        <span class="muted">· ${data.reviews_count} reviews</span></div>
      ${data.results.map((review) => `
        <div class="review">
          <div class="review-head">
            <b>${esc(review.author.name)}</b> ${stars(review.rating)}
            <span class="muted">stayed ${date(review.stay.check_in)} – ${date(review.stay.check_out)}</span>
          </div>
          <p>${esc(review.text)}</p>
        </div>`).join('')}`;
  } catch (error) {
    list.innerHTML = `<p class="muted">${esc(error.message)}</p>`;
  }
}
