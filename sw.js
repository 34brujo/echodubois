// Service worker de L'Écho du Bois.
// Deux stratégies : la page toujours fraîche, les images toujours rapides.
// Les images portent une empreinte dans leur adresse (?v=...), donc une image
// modifiée change d'adresse et n'est jamais servie périmée depuis le cache.

const CACHE = 'echo-du-bois-v3';
const SOCLE = ['./', './index.html', './manifest.json', './icone-192.png', './icone-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE)
      .then(c => c.addAll(SOCLE))
      .catch(() => {})            // une ressource manquante ne doit pas bloquer l'installation
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(noms => Promise.all(noms.filter(n => n !== CACHE).map(n => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // la page elle-même : le réseau d'abord, le cache en secours hors connexion
  if (req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
    e.respondWith(
      fetch(req)
        .then(rep => {
          const copie = rep.clone();
          caches.open(CACHE).then(c => c.put(req, copie)).catch(() => {});
          return rep;
        })
        .catch(() => caches.match(req).then(r => r || caches.match('./index.html')))
    );
    return;
  }

  // images et icônes : le cache d'abord, puisque leur adresse change quand elles changent
  e.respondWith(
    caches.match(req).then(enCache => enCache || fetch(req).then(rep => {
      if (rep && rep.status === 200 && rep.type === 'basic') {
        const copie = rep.clone();
        caches.open(CACHE).then(c => c.put(req, copie)).catch(() => {});
      }
      return rep;
    }))
  );
});
