import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import { ProtectedRoute } from './routes/ProtectedRoute'
import { AppLayout } from './layouts/AppLayout'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import OrdersPage from './pages/OrdersPage'
import MenuPage from './pages/MenuPage'
import KitchenDisplayPage from './pages/KitchenDisplayPage'
import InventoryPage from './pages/InventoryPage'
import AnalyticsPage from './pages/AnalyticsPage'
import ComingSoonPage from './pages/ComingSoonPage'
import { Navigate } from 'react-router-dom'

// WHY a single shared QueryClient created outside the component: creating it
// inside App() would re-instantiate the cache on every re-render, defeating
// the point of TanStack Query's caching.
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      // WHY refetchOnWindowFocus: false for Phase 1: a kitchen tablet that
      // stays open all day would otherwise refetch every time it wakes from
      // sleep. Individual queries (like the dashboard) opt into their own
      // refetchInterval instead, which is more predictable for this use case.
      refetchOnWindowFocus: false,
    },
  },
})

// WHY a separate component wrapping /login instead of putting this logic in
// LoginPage itself: keeps LoginPage focused purely on the form, and keeps
// "redirect already-logged-in users away from /login" as a routing concern.
function LoginRoute() {
  const { user, isLoading } = useAuth()
  if (isLoading) return null
  if (user) return <Navigate to="/" replace />
  return <LoginPage />
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginRoute />} />
      <Route
        path="/*"
        element={
          <ProtectedRoute>
            <AppLayout>
              <Routes>
                <Route path="/" element={<DashboardPage />} />
                <Route path="/orders" element={<OrdersPage />} />
                <Route path="/kitchen" element={<KitchenDisplayPage />} />
                <Route path="/menu" element={<MenuPage />} />
                <Route path="/inventory" element={<InventoryPage />} />
                <Route path="/analytics" element={<AnalyticsPage />} />
                <Route path="/expenses" element={<ComingSoonPage title="Expense Management" />} />
              </Routes>
            </AppLayout>
          </ProtectedRoute>
        }
      />
    </Routes>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  )
}
