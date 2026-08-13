import { useEffect, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { tokenStorage } from '../services/apiClient'

// WHY this hook lives separately from apiClient.ts (which handles plain
// HTTP) instead of folding websocket logic into it: HTTP requests and a
// long-lived WebSocket connection have completely different lifecycles — a
// WS connection needs to be opened once per app session and reconnect on
// its own schedule, not per-request like axios calls. Keeping them apart
// avoids a confusing mixed-concerns module.
//
// WHY invalidating TanStack Query caches on a WS message instead of directly
// patching query data: spec section 22 requires "all connected devices...
// receive the update immediately" — invalidation triggers an automatic
// refetch of whatever's currently on screen (orders list, dashboard,
// kitchen board), which is simpler and less error-prone than hand-writing a
// cache-patching function for every possible query shape those screens use.
export function useOrderEvents() {
  const queryClient = useQueryClient()
  const reconnectAttempt = useRef(0)

  useEffect(() => {
    let socket: WebSocket | null = null
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null
    let cancelled = false

    function connect() {
      const token = tokenStorage.getAccess()
      if (!token || cancelled) return

      // WHY location.host + a computed ws/wss scheme instead of a hardcoded
      // URL: mirrors the same "never hardcode a backend host" principle as
      // apiClient.ts's relative /api paths — Nginx's /ws/ location block
      // (see nginx/default.conf) proxies this to the backend regardless of
      // what domain the app is actually deployed behind.
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      socket = new WebSocket(`${protocol}//${window.location.host}/ws/orders?token=${token}`)

      socket.onopen = () => {
        reconnectAttempt.current = 0
      }

      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data)
          if (message.type === 'order.created' || message.type === 'order.status_changed') {
            queryClient.invalidateQueries({ queryKey: ['orders'] })
            queryClient.invalidateQueries({ queryKey: ['dashboard'] })
          }
        } catch {
          // Malformed message — ignore rather than crash the socket handler.
        }
      }

      socket.onclose = () => {
        if (cancelled) return
        // WHY exponential backoff capped at 30s instead of a fixed retry
        // interval: spec section 23 ("Connection Lost... automatically
        // reconnect") without backoff would hammer the server with
        // reconnect attempts during a real outage; capped backoff recovers
        // quickly for a momentary blip while staying gentle during a longer
        // one.
        const delay = Math.min(1000 * 2 ** reconnectAttempt.current, 30_000)
        reconnectAttempt.current += 1
        reconnectTimer = setTimeout(connect, delay)
      }
    }

    connect()

    return () => {
      cancelled = true
      if (reconnectTimer) clearTimeout(reconnectTimer)
      socket?.close()
    }
  }, [queryClient])
}
