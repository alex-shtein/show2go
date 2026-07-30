/** Хук пошаговой подгрузки списков кнопкой «Показать ещё» (без авто-скролла).
 *  Грузит батчами по PAGE_SIZE. Пока последний батч полный (== PAGE_SIZE) —
 *  hasMore=true, и виджет показывает кнопку «Показать ещё». Клик грузит следующий
 *  батч и дописывает его к списку. Никакого IntersectionObserver. */
import { useState, useEffect, useRef, useCallback } from 'react'

const PAGE_SIZE = 60

/**
 * @param {function({ limit: number, offset: number }): Promise<any[]>} fetcher
 * @param {any[]} deps — зависимости для сброса (например фильтры/вкладка)
 */
export function useInfiniteScroll(fetcher, deps = []) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(false)       // первичная загрузка
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState(null)
  const [hasMore, setHasMore] = useState(false)

  const offsetRef = useRef(0)
  const inFlightRef = useRef(false)
  const fetcherRef = useRef(fetcher)
  fetcherRef.current = fetcher

  const loadPage = useCallback(async (isFirst) => {
    if (inFlightRef.current) return
    inFlightRef.current = true
    if (isFirst) setLoading(true)
    else setLoadingMore(true)
    setError(null)
    try {
      const offset = isFirst ? 0 : offsetRef.current
      const batch = await fetcherRef.current({ limit: PAGE_SIZE, offset })
      const result = Array.isArray(batch) ? batch : []
      setItems(prev => (isFirst ? result : [...prev, ...result]))
      offsetRef.current = offset + result.length
      // Полный батч — вероятно, есть ещё; неполный — конец списка
      setHasMore(result.length === PAGE_SIZE)
    } catch (err) {
      setError(err.message || 'Ошибка загрузки')
    } finally {
      inFlightRef.current = false
      setLoading(false)
      setLoadingMore(false)
    }
  }, [])

  useEffect(() => {
    offsetRef.current = 0
    inFlightRef.current = false
    setItems([])
    setHasMore(false)
    setError(null)
    loadPage(true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  const loadMore = useCallback(() => loadPage(false), [loadPage])

  return { items, loading, loadingMore, error, hasMore, loadMore }
}
