import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import AccessDeniedPage from '../pages/AccessDeniedPage'
import { LoadingState, SurfaceCard } from './ui'

function AuthLoadingFallback() {
  return (
    <div className="public-page">
      <SurfaceCard>
        <LoadingState />
      </SurfaceCard>
    </div>
  )
}

export function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) return <AuthLoadingFallback />
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location }} />
  return children
}

export function GuestRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth()
  if (isLoading) return <AuthLoadingFallback />
  if (isAuthenticated) return <Navigate to="/dashboard" replace />
  return children
}

export function AdminRoute({ children }) {
  const { isAuthenticated, isLoading, user } = useAuth()
  const location = useLocation()

  if (isLoading) return <AuthLoadingFallback />
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location }} />
  if (!user || user.role !== 'admin') return <AccessDeniedPage />
  return children
}
