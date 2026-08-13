import { Navigate } from 'react-router-dom'
import type { ReactNode } from 'react'
import { useAuth } from '../contexts/AuthContext'

// WHY this checks isLoading before deciding to redirect: see the comment in
// AuthContext.tsx — without this guard, a logged-in user with a valid token
// stored in localStorage would briefly get bounced to /login on every page
// refresh while the /auth/me call is still in flight.
export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center text-slate-500">
        Loading...
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}
