import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

// WHY register the service worker only in production builds: hot-reload
// during `npm run dev` conflicts with a service worker aggressively caching
// requests, which would show developers stale code after every edit.
if ('serviceWorker' in navigator && import.meta.env.PROD) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/service-worker.js').catch(() => {
      // Non-fatal: the app still works fully without PWA install support.
    })
  })
}
