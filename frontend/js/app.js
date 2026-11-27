// Entry point: header, routes, session changes.

import { logout, session } from './api.js';
import { navigate, route, startRouter } from './router.js';
import { esc, toast } from './ui.js';
import { loginView, registerView } from './views/auth.js';
import { bookingsView } from './views/bookings.js';
import { homeView } from './views/home.js';
import { landlordView, listingFormView } from './views/landlord.js';
import { listingView } from './views/listing.js';

function renderHeader() {
  const nav = document.getElementById('nav');
  const user = session.user;

  if (!user) {
    nav.innerHTML = `
      <a href="#/login" class="nav-link">Log in</a>
      <a href="#/register" class="btn btn-primary btn-small">Sign up</a>`;
    return;
  }

  nav.innerHTML = `
    ${user.role === 'landlord'
      ? '<a href="#/landlord" class="nav-link">My dashboard</a>'
      : '<a href="#/bookings" class="nav-link">My bookings</a>'}
    <span class="user-pill" title="${esc(user.email)}">${user.role === 'landlord' ? '🔑' : '🧳'} ${esc(user.name)}</span>
    <button class="btn btn-ghost btn-small" id="logout">Log out</button>`;

  nav.querySelector('#logout').addEventListener('click', async () => {
    await logout();
    toast('See you soon! 👋');
    navigate('/');
  });
}

route('/', homeView);
route('/listings/:id', listingView);
route('/login', loginView);
route('/register', registerView);
route('/bookings', bookingsView);
route('/landlord', landlordView);
route('/landlord/listings/new', listingFormView);
route('/landlord/listings/:id/edit', listingFormView);

window.addEventListener('session-changed', renderHeader);
renderHeader();

startRouter(document.getElementById('app'), (container) => {
  container.innerHTML = '<div class="empty card">Page not found 🥀 <a href="#/">Go home</a></div>';
});
