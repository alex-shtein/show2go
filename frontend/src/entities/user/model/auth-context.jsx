/** Контекст аутентификации: хранит account и токены, предоставляет login/logout. */
import { createContext, useContext, useState, useEffect, useRef } from 'react'
import { apiFetch } from '../../../shared/api/client'
import { refreshTokens, logout as apiLogout } from '../api/auth'
import { decodeJwtPayload, secondsUntilExpiry } from '../../../shared/lib/decodeJwt'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [account, setAccount] = useState(null)
  const [loading, setLoading] = useState(true)
  const [isBanned, setIsBanned] = useState(false)
  const refreshTimerRef = useRef(null)

  function scheduleRefresh(accessToken) {
    if (refreshTimerRef.current) clearTimeout(refreshTimerRef.current)
    const secsLeft = secondsUntilExpiry(accessToken)
    const delay = Math.max((secsLeft - 60) * 1000, 0)
    refreshTimerRef.current = setTimeout(async () => {
      const rt = localStorage.getItem('refreshToken')
      if (!rt) return
      try {
        const tokens = await refreshTokens({ refresh_token: rt })
        localStorage.setItem('accessToken', tokens.access_token)
        localStorage.setItem('refreshToken', tokens.refresh_token)
        const payload = decodeJwtPayload(tokens.access_token)
        if (payload) {
          setAccount({ account_id: payload.sub, is_organizer: payload.is_organizer ?? false, role: payload.role ?? 'user' })
        }
        scheduleRefresh(tokens.access_token)
      } catch {
        handleForcedLogout()
      }
    }, delay)
  }

  function handleForcedLogout() {
    clearTimeout(refreshTimerRef.current)
    localStorage.removeItem('accessToken')
    localStorage.removeItem('refreshToken')
    setAccount(null)
    setIsBanned(false)
  }

  useEffect(() => {
    const token = localStorage.getItem('accessToken')
    if (token) {
      const secsLeft = secondsUntilExpiry(token)
      if (secsLeft > 0) {
        const payload = decodeJwtPayload(token)
        setAccount({ account_id: payload.sub, is_organizer: payload.is_organizer ?? false, role: payload.role ?? 'user' })
        scheduleRefresh(token)
      } else {
        const rt = localStorage.getItem('refreshToken')
        if (rt) {
          refreshTokens({ refresh_token: rt })
            .then(tokens => {
              localStorage.setItem('accessToken', tokens.access_token)
              localStorage.setItem('refreshToken', tokens.refresh_token)
              const payload = decodeJwtPayload(tokens.access_token)
              if (payload) {
                setAccount({ account_id: payload.sub, is_organizer: payload.is_organizer ?? false, role: payload.role ?? 'user' })
              }
              scheduleRefresh(tokens.access_token)
            })
            .catch(() => {
              localStorage.removeItem('accessToken')
              localStorage.removeItem('refreshToken')
            })
            .finally(() => setLoading(false))
          return
        }
        localStorage.removeItem('accessToken')
        localStorage.removeItem('refreshToken')
      }
    }
    setLoading(false)
    return () => clearTimeout(refreshTimerRef.current)
  }, [])

  useEffect(() => {
    window.addEventListener('auth:logout', handleForcedLogout)
    return () => window.removeEventListener('auth:logout', handleForcedLogout)
  }, [])

  useEffect(() => {
    function handleBanned() { setIsBanned(true) }
    window.addEventListener('auth:banned', handleBanned)
    return () => window.removeEventListener('auth:banned', handleBanned)
  }, [])

  function login({ access_token, refresh_token }) {
    localStorage.setItem('accessToken', access_token)
    localStorage.setItem('refreshToken', refresh_token)
    const payload = decodeJwtPayload(access_token)
    if (payload) {
      setAccount({ account_id: payload.sub, is_organizer: payload.is_organizer ?? false, role: payload.role ?? 'user' })
    }
    scheduleRefresh(access_token)
  }

  async function logout() {
    clearTimeout(refreshTimerRef.current)
    try { await apiLogout() } catch { /* игнорируем */ }
    localStorage.removeItem('accessToken')
    localStorage.removeItem('refreshToken')
    setAccount(null)
    setIsBanned(false)
  }

  return (
    <AuthContext.Provider value={{ account, loading, isBanned, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
