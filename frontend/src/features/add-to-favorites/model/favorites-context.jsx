/** Контекст избранного. Статусы подтягиваются лениво по показанным событиям
 *  (POST /favorites/check со списком id страницы) — весь набор избранного
 *  с сервера никогда не выгружается. */
import { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { checkFavorites, addFavorite, removeFavorite } from '../../../entities/event/api/user'
import { useAuth } from '../../../entities/user/model/auth-context'

const FavoritesContext = createContext(null)

export function FavoritesProvider({ children }) {
  const { account } = useAuth()
  const navigate = useNavigate()
  const [favoriteIds, setFavoriteIds] = useState(new Set())
  // id, уже проверенные на сервере — чтобы не спрашивать повторно при ре-рендерах
  const checkedRef = useRef(new Set())

  useEffect(() => {
    // Смена аккаунта — статусы неактуальны
    setFavoriteIds(new Set())
    checkedRef.current = new Set()
  }, [account?.account_id])

  /** Проверить статус избранного для показанных событий (батчем, только новые id). */
  const check = useCallback(async (eventIds) => {
    if (!account) return
    const fresh = eventIds.filter(id => !checkedRef.current.has(id))
    if (fresh.length === 0) return
    fresh.forEach(id => checkedRef.current.add(id))
    try {
      const favorited = await checkFavorites(fresh)
      if (Array.isArray(favorited) && favorited.length > 0) {
        setFavoriteIds(prev => new Set([...prev, ...favorited]))
      }
    } catch {
      // не критично: сердечки просто останутся пустыми, toggle всё равно сработает
      fresh.forEach(id => checkedRef.current.delete(id))
    }
  }, [account])

  /** Пометить события избранными без запроса (вкладка «Избранное» — они избранные по определению). */
  const markFavorited = useCallback((eventIds) => {
    eventIds.forEach(id => checkedRef.current.add(id))
    setFavoriteIds(prev => new Set([...prev, ...eventIds]))
  }, [])

  async function toggle(eventId) {
    // Гость не может добавлять в избранное — отправляем на вход
    if (!account) {
      navigate(`/auth/login?returnTo=/events/${eventId}`)
      return false
    }
    const isFav = favoriteIds.has(eventId)
    checkedRef.current.add(eventId)
    setFavoriteIds(prev => {
      const next = new Set(prev)
      isFav ? next.delete(eventId) : next.add(eventId)
      return next
    })
    try {
      if (isFav) await removeFavorite(eventId)
      else await addFavorite(eventId)
    } catch {
      setFavoriteIds(prev => {
        const next = new Set(prev)
        isFav ? next.add(eventId) : next.delete(eventId)
        return next
      })
    }
    return true
  }

  return (
    <FavoritesContext.Provider value={{ favoriteIds, check, markFavorited, toggle }}>
      {children}
    </FavoritesContext.Provider>
  )
}

export function useFavorites() {
  return useContext(FavoritesContext)
}
