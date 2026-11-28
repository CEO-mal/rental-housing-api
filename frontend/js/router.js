// Hash router: #/listings/5 -> view for '/listings/:id' with params {id: '5'}.

const routes = [];

export function route(pattern, view) {
  const keys = [];
  const regex = new RegExp(
    '^' + pattern.replace(/:(\w+)/g, (_, key) => { keys.push(key); return '([^/]+)'; }) + '/?$',
  );
  routes.push({ regex, keys, view });
}

export function navigate(path) {
  window.location.hash = path;
}

export function currentQuery() {
  const [, query = ''] = window.location.hash.slice(1).split('?');
  return new URLSearchParams(query);
}

export function startRouter(container, notFound) {
  let lastPath = null;

  async function render() {
    const [path = '/'] = (window.location.hash.slice(1) || '/').split('?');
    for (const { regex, keys, view } of routes) {
      const match = path.match(regex);
      if (match) {
        const params = Object.fromEntries(keys.map((key, i) => [key, decodeURIComponent(match[i + 1])]));
        // Scroll to the top only when we open another page; a new query on the same page
        // (filters, sorting, pagination) keeps the position and lets the view decide.
        if (path !== lastPath) window.scrollTo(0, 0);
        lastPath = path;
        await view(container, params, currentQuery());
        return;
      }
    }
    notFound(container);
  }

  window.addEventListener('hashchange', render);
  render();
  return render;
}
