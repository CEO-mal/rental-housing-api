// Home: search, filters, sorting, popular searches, listing cards, pagination.

import { listingArt } from '../art.js';
import { api } from '../api.js';
import { navigate } from '../router.js';
import { PROPERTY_TYPES, esc, price, rooms, showError, stars, typeLabel } from '../ui.js';

const PAGE_SIZE = 9;

const ORDERINGS = [
  ['-created_at', 'Newest first'],
  ['price', 'Price: low to high'],
  ['-price', 'Price: high to low'],
  ['-views_count', 'Most viewed'],
  ['-reviews_count', 'Most reviewed'],
];

export function listingCard(listing) {
  return `
    <a class="card listing-card" href="#/listings/${listing.id}">
      <div class="card-cover cover-${esc(listing.property_type)}">
        ${listingArt(listing)}
        ${listing.is_active ? '' : '<span class="badge badge-hidden">Hidden</span>'}
      </div>
      <div class="card-body">
        <div class="card-meta">${esc(typeLabel(listing.property_type))} · ${esc(rooms(listing.rooms))}</div>
        <h3 class="card-title">${esc(listing.title)}</h3>
        <div class="card-location">📍 ${esc(listing.city)}${listing.district ? `, ${esc(listing.district)}` : ''}</div>
        <div class="card-footer">
          <span class="card-price">${price(listing.price)}<small> / night</small></span>
          <span class="card-rating">${stars(listing.average_rating)}
            ${listing.reviews_count ? `<small>(${listing.reviews_count})</small>` : ''}</span>
        </div>
        <div class="card-views">👁 ${listing.views_count} views</div>
      </div>
    </a>`;
}

function filtersFromQuery(query) {
  return {
    search: query.get('search') || '',
    location: query.get('location') || '',
    price_min: query.get('price_min') || '',
    price_max: query.get('price_max') || '',
    rooms_min: query.get('rooms_min') || '',
    rooms_max: query.get('rooms_max') || '',
    property_type: query.getAll('property_type'),
    ordering: query.get('ordering') || '-created_at',
    page: query.get('page') || '1',
  };
}

function toHash(filters) {
  const query = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (Array.isArray(value)) value.forEach((item) => query.append(key, item));
    else if (value && !(key === 'page' && value === '1') && !(key === 'ordering' && value === '-created_at')) {
      query.set(key, value);
    }
  });
  const text = query.toString();
  return text ? `/?${text}` : '/';
}

// Set right before the page re-renders for new filters, so that the results are brought
// into view once they load (on phones they sit below the hero and the filter panel).
let scrollToResults = false;

export async function homeView(container, _params, query) {
  const filters = filtersFromQuery(query);

  container.innerHTML = `
    <section class="hero">
      <h1>Find your rosy place in Germany 🌸</h1>
      <p>Apartments, houses and rooms from Berlin to Munich — book in a few clicks.</p>
      <form class="search-bar" id="search-form">
        <input name="search" placeholder="Keywords: balcony, garden, altbau…" value="${esc(filters.search)}">
        <input name="location" placeholder="City, district or postal code" value="${esc(filters.location)}">
        <button class="btn btn-primary" type="submit">Search</button>
      </form>
      <div class="popular" id="popular"></div>
    </section>

    <div class="search-layout">
      <aside class="filters card">
        <form id="filters-form">
          <h3>Filters</h3>
          <label>Price per night, €</label>
          <div class="range">
            <input name="price_min" type="number" min="0" placeholder="from" value="${esc(filters.price_min)}">
            <input name="price_max" type="number" min="0" placeholder="to" value="${esc(filters.price_max)}">
          </div>
          <label>Rooms</label>
          <div class="range">
            <input name="rooms_min" type="number" min="0" step="0.5" placeholder="from" value="${esc(filters.rooms_min)}">
            <input name="rooms_max" type="number" min="0" step="0.5" placeholder="to" value="${esc(filters.rooms_max)}">
          </div>
          <label>Type</label>
          <div class="chips">
            ${Object.entries(PROPERTY_TYPES).map(([value, { label, emoji }]) => `
              <label class="chip">
                <input type="checkbox" name="property_type" value="${value}"
                  ${filters.property_type.includes(value) ? 'checked' : ''}>
                <span>${emoji} ${label}</span>
              </label>`).join('')}
          </div>
          <label>Sort by</label>
          <select name="ordering">
            ${ORDERINGS.map(([value, label]) => `
              <option value="${value}" ${filters.ordering === value ? 'selected' : ''}>${label}</option>`).join('')}
          </select>
          <button class="btn btn-primary btn-block" type="submit">Apply</button>
          <a class="btn btn-ghost btn-block" href="#/" id="reset-filters">Reset</a>
        </form>
      </aside>

      <section>
        <div class="results-head" id="results-head"></div>
        <div class="grid" id="results"><div class="loader">Loading…</div></div>
        <div class="pagination" id="pagination"></div>
      </section>
    </div>`;

  // Search bar and filter panel both update the URL; the router re-renders the page.
  const showResults = () => container.querySelector('#results-head')
    .scrollIntoView({ block: 'start' });

  // Same URL -> no re-render, just scroll; new URL -> re-render, then scroll after loading.
  const goTo = (hash) => {
    if (window.location.hash.slice(1) === hash) {
      showResults();
    } else {
      scrollToResults = true;
      navigate(hash);
    }
  };
  const apply = (changes) => goTo(toHash({ ...filters, ...changes, page: '1' }));

  container.querySelector('#search-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    apply({ search: form.get('search').trim(), location: form.get('location').trim() });
  });

  container.querySelector('#filters-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    apply({
      price_min: form.get('price_min'), price_max: form.get('price_max'),
      rooms_min: form.get('rooms_min'), rooms_max: form.get('rooms_max'),
      property_type: form.getAll('property_type'), ordering: form.get('ordering'),
    });
  });

  container.querySelector('#reset-filters').addEventListener('click', (event) => {
    event.preventDefault();
    goTo('/');
  });
  container.querySelector('#pagination').addEventListener('click', (event) => {
    const link = event.target.closest('a.page');
    if (!link) return;
    event.preventDefault();
    goTo(link.getAttribute('href').slice(1));
  });

  loadPopular(container, apply);
  loadResults(container, filters);
}

async function loadPopular(container, apply) {
  try {
    const popular = await api('/analytics/searches/popular/', { params: { limit: 6 } });
    if (!popular.length) return;
    const box = container.querySelector('#popular');
    box.innerHTML = `<span class="muted">Popular:</span> ${popular
      .map((item) => `<button class="chip-link" data-keyword="${esc(item.keyword)}">${esc(item.keyword)}</button>`)
      .join('')}`;
    box.querySelectorAll('[data-keyword]').forEach((button) => {
      button.addEventListener('click', () => apply({ search: button.dataset.keyword }));
    });
  } catch {
    /* popular searches are optional */
  }
}

async function loadResults(container, filters) {
  const results = container.querySelector('#results');
  try {
    const { page, ...params } = filters;
    const data = await api('/listings/', { params: { ...params, page, page_size: PAGE_SIZE } });

    container.querySelector('#results-head').innerHTML =
      `<h2>${data.count} ${data.count === 1 ? 'place' : 'places'} found</h2>`;

    results.innerHTML = data.results.length
      ? data.results.map(listingCard).join('')
      : '<div class="empty card">Nothing found 🥲 Try other filters.</div>';

    const pages = Math.ceil(data.count / PAGE_SIZE);
    const current = Number(page);
    container.querySelector('#pagination').innerHTML = pages > 1
      ? Array.from({ length: pages }, (_, i) => i + 1)
        .map((n) => `<a class="page ${n === current ? 'active' : ''}" href="#${toHash({ ...filters, page: String(n) })}">${n}</a>`)
        .join('')
      : '';
  } catch (error) {
    results.innerHTML = `<div class="empty card">${esc(error.fullMessage || error.message)}</div>`;
    if (error.status !== 400) showError(error);
  }

  if (scrollToResults) {
    scrollToResults = false;
    container.querySelector('#results-head').scrollIntoView({ block: 'start' });
  }
}
