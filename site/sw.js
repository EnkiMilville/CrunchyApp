// Service worker : permet d'ouvrir l'app sans réseau.
// Réseau d'abord (page et catalogue toujours à jour quand on est connecté), et copie dans le
// cache ; sans réseau, on sert la dernière copie. Les affiches (serveurs de Crunchyroll) ne
// sont pas gérées : elles demandent le réseau.

const CACHE = "crunchyapp";
const FICHIERS = ["./", "index.html", "style.css", "app.js", "manifest.json",
                  "icones/icone-192.png", "icones/icone-512.png", "catalogue.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FICHIERS)));
  self.skipWaiting();
});

self.addEventListener("activate", () => self.clients.claim());

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  e.respondWith(
    fetch(e.request)
      .then((reponse) => {
        const copie = reponse.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copie));
        return reponse;
      })
      .catch(() => caches.match(e.request, { ignoreSearch: true }))
  );
});
