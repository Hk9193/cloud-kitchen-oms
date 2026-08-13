// WHY a hand-written minimal service worker instead of a full Workbox setup
// for Phase 1: the spec's PWA requirement (section 16) is "installable +
// has a service worker", not full offline order-taking (which would need
// a background-sync queue for POSTed orders — real complexity better suited
// to Phase 8 "PWA + mobile optimization"). This gives an installable app
// with basic app-shell caching now, without over-building before it's needed.

const CACHE_NAME = 'cloud-kitchen-oms-shell-v1'
const APP_SHELL = ['/', '/manifest.json']

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL))
  )
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key)))
    )
  )
  self.clients.claim()
})

// WHY network-first (not cache-first) for navigation/API requests: order
// data must always be fresh — a cached stale dashboard could hide a new
// order from the kitchen. Cache is purely a fallback for the "Connection
// Lost" case described in spec section 23, not a performance optimization
// that could serve stale data ahead of the network.
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return

  event.respondWith(
    fetch(event.request)
      .then((response) => {
        const clone = response.clone()
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone))
        return response
      })
      .catch(() => caches.match(event.request))
  )
})
