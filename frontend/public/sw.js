const PREFIX = 'clipforge-'
const CACHE = `${PREFIX}v6`
const SHELL = ['/', '/manifest.webmanifest', '/icon.svg', '/icon-192.png', '/icon-512.png']

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting()
  }
})

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then(async (cache) => {
      await cache.addAll(SHELL)
      try {
        const page = await cache.match('/')
        if (page) {
          const html = await page.text()
          const urls = [...html.matchAll(/(?:src|href)=["'](\/assets\/[^"']+)["']/g)].map((m) => m[1])
          const seen = new Set()
          for (const url of urls) {
            if (seen.has(url)) continue
            seen.add(url)
            try {
              const res = await fetch(url)
              if (res.ok) await cache.put(url, res.clone())
            } catch {}
          }
        }
      } catch {}
    })
  )
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key.startsWith(PREFIX) && key !== CACHE).map((key) => caches.delete(key)))
    ).then(() => self.clients.claim())
  )
})

self.addEventListener('fetch', (event) => {
  const request = event.request
  const url = new URL(request.url)

  if (request.method !== 'GET' || request.headers.has('range')) return
  if (url.origin !== self.location.origin) return
  if (/^\/(api|media|motion)(\/|$)/.test(url.pathname)) return

  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request).then(async (res) => {
        if (res.ok && res.type === 'basic') {
          const cache = await caches.open(CACHE)
          cache.put('/', res.clone()).catch(() => {})
          return res
        }
        if (res.status >= 500) {
          const hit = await caches.match('/')
          if (hit) return hit
        }
        return res
      }).catch(async () => {
        const hit = await caches.match('/')
        return hit || new Response(
          '<!doctype html><html><body style="background:#09090b;color:#f4f4f6;font-family:sans-serif;padding:30px;text-align:center;"><h2>ClipForge Offline</h2><p>Backend unreachable. Start ClipForge via ./start.ps1 or ./start.sh.</p></body></html>',
          { headers: { 'Content-Type': 'text/html' } }
        )
      })
    )
    return
  }

  if (!/\.(js|css|woff2?|ttf|png|svg|ico|webmanifest)$/.test(url.pathname)) return

  event.respondWith(
    caches.open(CACHE).then(async (cache) => {
      const cached = await cache.match(request)
      if (cached) return cached
      try {
        const response = await fetch(request)
        if (response.ok && response.type === 'basic') {
          await cache.put(request, response.clone())
        }
        return response
      } catch {
        return new Response('', { status: 504, statusText: 'Offline' })
      }
    })
  )
})
