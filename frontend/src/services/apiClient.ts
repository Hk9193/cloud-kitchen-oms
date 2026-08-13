import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'

// WHY baseURL is empty ('') rather than an absolute URL: every request uses a
// relative path like `/api/auth/login`. In dev, Vite's proxy (vite.config.ts)
// forwards `/api/*` to the FastAPI backend; in production, Nginx does the
// same job (nginx/default.conf). The frontend bundle therefore never
// hardcodes a backend host, satisfying the "cloud-provider independent"
// requirement — the same built JS works behind any domain.
export const apiClient = axios.create({ baseURL: '' })

const ACCESS_TOKEN_KEY = 'oms_access_token'
const REFRESH_TOKEN_KEY = 'oms_refresh_token'

export const tokenStorage = {
  // WHY localStorage instead of an in-memory variable: a page refresh (very
  // common on a kitchen tablet left open all day) would otherwise log the
  // user out every time. Trade-off: localStorage is vulnerable to XSS token
  // theft, which is why access tokens are kept short-lived (30 min, see
  // backend app/core/config.py) — the refresh token is the sensitive one,
  // and this is an accepted trade-off for Phase 1 pending a future
  // httpOnly-cookie based refresh flow.
  getAccess: () => localStorage.getItem(ACCESS_TOKEN_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_TOKEN_KEY),
  set: (access: string, refresh: string) => {
    localStorage.setItem(ACCESS_TOKEN_KEY, access)
    localStorage.setItem(REFRESH_TOKEN_KEY, refresh)
  },
  setAccess: (access: string) => localStorage.setItem(ACCESS_TOKEN_KEY, access),
  clear: () => {
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
  },
}

apiClient.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// WHY a response interceptor that retries once on 401: the access token
// expires every 30 minutes, but the user might be mid-shift on the Kitchen
// Display for hours. Rather than kicking them back to the login screen every
// half hour, we silently exchange the refresh token for a new access token
// and replay the original request — the user never notices.
let isRefreshing = false
let pendingQueue: Array<() => void> = []

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }

    if (error.response?.status !== 401 || originalRequest._retry || originalRequest.url?.includes('/auth/')) {
      return Promise.reject(error)
    }

    const refreshToken = tokenStorage.getRefresh()
    if (!refreshToken) {
      tokenStorage.clear()
      return Promise.reject(error)
    }

    originalRequest._retry = true

    if (isRefreshing) {
      // WHY queue concurrent requests instead of each firing its own refresh
      // call: if 3 dashboard widgets all 401 at the same moment, we don't
      // want 3 simultaneous refresh calls racing each other and potentially
      // invalidating each other's new tokens.
      return new Promise((resolve) => {
        pendingQueue.push(() => resolve(apiClient(originalRequest)))
      })
    }

    isRefreshing = true
    try {
      const { data } = await axios.post('/api/auth/refresh', { refresh_token: refreshToken })
      tokenStorage.setAccess(data.access_token)
      pendingQueue.forEach((cb) => cb())
      pendingQueue = []
      return apiClient(originalRequest)
    } catch (refreshError) {
      tokenStorage.clear()
      pendingQueue = []
      window.location.href = '/login'
      return Promise.reject(refreshError)
    } finally {
      isRefreshing = false
    }
  }
)
