/** Обёртка для маршрутов, требующих авторизации (и опционально — роли). */
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../../entities/user/model/auth-context'

export function ProtectedRoute({ role }) {
  const { account, loading } = useAuth()
  const location = useLocation()

  if (loading) return null

  if (!account) {
    return <Navigate to={`/auth/login?returnTo=${encodeURIComponent(location.pathname)}`} replace />
  }

  if (role) {
    const isAdmin = account.role === 'admin' || account.role === 'superadmin'
    if (role === 'admin' && !isAdmin) {
      return <Navigate to="/events" replace />
    }
  }

  return <Outlet />
}
