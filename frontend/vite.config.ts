import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// WHY a /api proxy in dev: lets the frontend call relative paths like
// `/api/auth/login` in every environment. In dev, Vite forwards those to the
// FastAPI backend (avoiding CORS friction during local development). In
// production, Nginx does the equivalent proxying (see nginx/default.conf) so
// the frontend code never needs to know the backend's actual host/port —
// keeping it provider-independent per the project's deployment requirement.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.VITE_API_PROXY_TARGET || 'http://localhost:8000',
        changeOrigin: true,
      },
      '/ws': {
        target: process.env.VITE_API_PROXY_TARGET || 'http://localhost:8000',
        ws: true,
      },
    },
  },
})
