/** Каталог событий с фильтрами, бесконечной прокруткой и переключением вида. */
import { useState, useMemo, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { RiCalendarEventLine } from 'react-icons/ri'
import { getEvents, getEventsCount, getCashbackPercent } from '../../../../entities/event/api/user'
import { EventCard, minTierPrice } from '../../../../entities/event'
import { useFavorites } from '../../../../features/add-to-favorites'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { FiltersPanel } from '../FiltersPanel/FiltersPanel'
import { EventsCatalogSkeleton } from '../EventsCatalogSkeleton/EventsCatalogSkeleton'
import styles from './EventsCatalog.module.css'

export function EventsCatalog() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [totalCount, setTotalCount] = useState(null)
  const [cashbackPercent, setCashbackPercent] = useState(0)
  const { favoriteIds, check, toggle } = useFavorites()

  const filters = {
    search:   searchParams.get('search')   || '',
    category: searchParams.get('category') || '',
    city:     searchParams.get('city')     || '',
    priceMin: searchParams.get('priceMin') || '',
    priceMax: searchParams.get('priceMax') || '',
  }
  const selectedDate = searchParams.get('date') || null
  const sortBy       = searchParams.get('sort')  || 'date_asc'
  const viewMode     = searchParams.get('view')  || 'grid'

  function updateParams(updates) {
    setSearchParams(prev => {
      const next = new URLSearchParams(prev)
      Object.entries(updates).forEach(([key, val]) => {
        if (val) next.set(key, val)
        else next.delete(key)
      })
      return next
    }, { replace: true })
  }

  function setFilters(f) {
    updateParams({ search: f.search, category: f.category, city: f.city, priceMin: f.priceMin, priceMax: f.priceMax })
  }

  function setSelectedDate(date) { updateParams({ date: date || '' }) }
  function setSortBy(sort)        { updateParams({ sort }) }
  function setViewMode(view)      { updateParams({ view }) }

  function handleReset() { setSearchParams({}, { replace: true }) }

  useEffect(() => {
    getCashbackPercent().then(d => setCashbackPercent(d.cashback_percent ?? 0)).catch(() => {})
  }, [])

  useEffect(() => {
    getEventsCount({ category: filters.category || undefined, city: filters.city || undefined })
      .then(data => setTotalCount(data.total))
      .catch(() => setTotalCount(null))
  }, [filters.category, filters.city])

  const fetcher = useMemo(
    () => ({ limit, offset }) => getEvents({ category: filters.category || undefined, city: filters.city || undefined, limit, offset }),
    [filters.category, filters.city]
  )

  const { items, loading, error, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    fetcher, [filters.category, filters.city]
  )

  // Статус избранного — только для показанных событий (батчем по странице)
  useEffect(() => {
    if (items.length > 0) check(items.map(e => e.id))
  }, [items, check])

  const displayed = useMemo(() => {
    let result = items
    if (filters.search.trim()) {
      const q = filters.search.toLowerCase()
      result = result.filter(e => e.title.toLowerCase().includes(q) || (e.description && e.description.toLowerCase().includes(q)))
    }
    if (selectedDate) result = result.filter(e => e.starts_at && e.starts_at.slice(0, 10) === selectedDate)
    if (filters.priceMin !== '') result = result.filter(e => minTierPrice(e.tiers) >= Number(filters.priceMin))
    if (filters.priceMax !== '') result = result.filter(e => minTierPrice(e.tiers) <= Number(filters.priceMax))
    const arr = [...result]
    switch (sortBy) {
      case 'date_asc':   arr.sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at)); break
      case 'date_desc':  arr.sort((a, b) => new Date(b.starts_at) - new Date(a.starts_at)); break
      case 'price_asc':  arr.sort((a, b) => minTierPrice(a.tiers) - minTierPrice(b.tiers)); break
      case 'price_desc': arr.sort((a, b) => minTierPrice(b.tiers) - minTierPrice(a.tiers)); break
      case 'name_asc':   arr.sort((a, b) => a.title.localeCompare(b.title, 'ru')); break
      default: break
    }
    return arr
  }, [items, filters.search, selectedDate, filters.priceMin, filters.priceMax, sortBy])

  // totalCount считается сервером только по category/city. Поиск/дата/цена
  // режут результат на клиенте — при них считаем по фактически показанному.
  const hasClientFilters =
    filters.search.trim() !== '' || !!selectedDate ||
    filters.priceMin !== '' || filters.priceMax !== ''
  const count = hasClientFilters ? displayed.length : (totalCount ?? displayed.length)

  return (
    <div className={styles.page}>
      <FiltersPanel
        filters={filters} onChange={setFilters} onReset={handleReset}
        viewMode={viewMode} onViewModeChange={setViewMode}
        selectedDate={selectedDate} onDateChange={setSelectedDate}
        count={count} sortBy={sortBy} onSortChange={setSortBy}
      />

      {loading && <EventsCatalogSkeleton />}
      {!loading && error && <div className={styles.error}>Ошибка: {error}</div>}
      {!loading && !error && displayed.length === 0 && (
        <div className={styles.empty}>
          <RiCalendarEventLine className={styles.emptyIcon} />
          <div>Мероприятий по вашему запросу не найдено</div>
        </div>
      )}
      {!loading && !error && displayed.length > 0 && (
        <div className={viewMode === 'grid' ? styles.grid : 'events-list'}>
          {displayed.map(event => (
            <EventCard key={event.id} event={event}
              isFav={favoriteIds.has(event.id)}
              onFavToggle={() => toggle(event.id)}
              cashbackPercent={cashbackPercent}
            />
          ))}
        </div>
      )}

      {!loading && !error && hasMore && <ShowMoreButton onClick={loadMore} loading={loadingMore} />}
    </div>
  )
}
