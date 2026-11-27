// Login and registration.

import { api, login } from '../api.js';
import { navigate } from '../router.js';
import { showError, toast, withBusy } from '../ui.js';

function afterLogin(user, query) {
  toast(`Welcome, ${user.name}! 🌸`);
  navigate(query.get('next') || (user.role === 'landlord' ? '/landlord' : '/'));
}

export function loginView(container, _params, query) {
  container.innerHTML = `
    <div class="auth card">
      <h1>Welcome back 🌷</h1>
      <form class="form" id="login-form">
        <label>Email<input type="email" name="email" autocomplete="email" required></label>
        <label>Password<input type="password" name="password" autocomplete="current-password" required></label>
        <button class="btn btn-primary btn-block" type="submit">Log in</button>
      </form>
      <p class="muted center">No account yet? <a href="#/register">Sign up</a></p>
    </div>`;

  const form = container.querySelector('#login-form');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    await withBusy(form.querySelector('button'), async () => {
      try {
        afterLogin(await login(form.email.value, form.password.value), query);
      } catch (error) {
        showError(error);
      }
    });
  });
}

export function registerView(container, _params, query) {
  container.innerHTML = `
    <div class="auth card">
      <h1>Create an account 🌸</h1>
      <form class="form" id="register-form">
        <label>Name<input name="name" autocomplete="name" required maxlength="150"></label>
        <label>Email<input type="email" name="email" autocomplete="email" required></label>
        <label>Password<input type="password" name="password" autocomplete="new-password" required minlength="8"></label>
        <div class="role-choice">
          <label class="role"><input type="radio" name="role" value="tenant" checked>
            <span>🧳 <b>I want to rent</b><br><small>search and book places</small></span></label>
          <label class="role"><input type="radio" name="role" value="landlord">
            <span>🔑 <b>I rent out</b><br><small>publish listings</small></span></label>
        </div>
        <button class="btn btn-primary btn-block" type="submit">Sign up</button>
      </form>
      <p class="muted center">Already registered? <a href="#/login">Log in</a></p>
    </div>`;

  const form = container.querySelector('#register-form');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    await withBusy(form.querySelector('button'), async () => {
      try {
        await api('/auth/register/', {
          method: 'POST',
          body: {
            name: form.name.value, email: form.email.value,
            password: form.password.value, role: form.role.value,
          },
        });
        afterLogin(await login(form.email.value, form.password.value), query);
      } catch (error) {
        showError(error);
      }
    });
  });
}
