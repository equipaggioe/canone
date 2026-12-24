// The service worker of a PWA of Flutter (flutter.md of canone, «Web»), copied without edits to
// web/ of each app. The app registers it as `sw.js?app=<piece>&version=<version>` with the scope
// `./`, the route of its PWA: a new version is a new script, which installs again.
//
// It shows each push, tells an open window of its scope, opens the route of a tapped push, sends
// the server the subscription the browser renews, and answers a navigation that the network loses
// with offline.html, the only file it keeps. Nothing else passes through it: neither the app nor
// /api/*.

const params = new URL(self.location.href).searchParams;
const app = params.get('app');
const version = params.get('version');
if (!app || !version) {
  throw new Error(`sw.js without app or version: ${self.location.href}`);
}
const cacheName = `offline-${version}`;
const offline = new URL('offline.html', self.registration.scope).href;

self.addEventListener('install', (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(cacheName);
      // no-cache, as Caddy serves it: the copy of this version, not one the HTTP cache kept.
      await cache.add(new Request(offline, { cache: 'no-cache' }));
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      for (const name of await caches.keys()) {
        if (name !== cacheName) {
          await caches.delete(name);
        }
      }
      await self.clients.claim();
    })(),
  );
});

// Only the navigations: the network, and offline.html if it fails.
self.addEventListener('fetch', (event) => {
  if (event.request.mode !== 'navigate') {
    return;
  }
  event.respondWith(
    (async () => {
      try {
        return await fetch(event.request);
      } catch (error) {
        const page = await caches.match(offline, { cacheName });
        if (!page) {
          throw error;
        }
        return page;
      }
    })(),
  );
});

// The windows of the PWA, the ones under its scope.
async function windows() {
  const all = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
  return all.filter((client) => client.url.startsWith(self.registration.scope));
}

// transversal.md of canone, «Push»: a declarative push message, web_push 8030, whose navigate is
// relative to the scope. Chrome and Firefox do not show it by themselves.
self.addEventListener('push', (event) => {
  const message = event.data.json();
  if (message.web_push !== 8030) {
    throw new Error(`A push that is not declarative: ${JSON.stringify(message)}`);
  }
  const { title, body, navigate, tag } = message.notification;
  event.waitUntil(
    (async () => {
      await self.registration.showNotification(title, {
        body,
        tag,
        icon: new URL('icons/Icon-192.png', self.registration.scope).href,
        data: { navigate },
      });
      for (const client of await windows()) {
        client.postMessage({ kind: 'shown', title, body });
      }
    })(),
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const { navigate } = event.notification.data;
  event.waitUntil(
    (async () => {
      const [open] = await windows();
      if (open) {
        await open.focus();
        open.postMessage({ kind: 'opened', navigate });
        return;
      }
      await self.clients.openWindow(new URL(navigate, self.registration.scope).href);
    })(),
  );
});

// sveltekit.md of canone, «Push»: Firefox fires it without newSubscription, so it subscribes again
// with the key of the server and sends what it gets.
self.addEventListener('pushsubscriptionchange', (event) => {
  event.waitUntil(
    (async () => {
      const answer = await fetch('/api/account/push/key');
      if (!answer.ok) {
        throw new Error(`GET /api/account/push/key: ${answer.status}`);
      }
      const { key } = await answer.json();
      const subscription = await self.registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: key,
      });
      const sent = await fetch('/api/account/push/subscription', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...subscription.toJSON(), app }),
      });
      if (!sent.ok) {
        throw new Error(`PUT /api/account/push/subscription: ${sent.status}`);
      }
    })(),
  );
});
