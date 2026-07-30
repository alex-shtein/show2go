/** Сетка избранных событий с подгрузкой кнопкой «Показать ещё». */
import { useMemo, useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { RiHeartLine } from 'react-icons/ri'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { getFavoriteEvents, getCashbackPercent } from '../../../../entities/event/api/user'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { useFavorites } from '../../../../features/add-to-favorites'
import { EventCard } from '../../../../entities/event'
import { CardGridSkeleton } from '../../../../shared/ui/Skeleton'
import styles from './FavoritesList.module.css'

export function FavoritesList() {
  const navigate = useNavigate()
  const { account } = useAuth()
  const { favoriteIds, markFavorited, toggle } = useFavorites()
  const [cashbackPercent, setCashbackPercent] = useState(0)

  useEffect(() => {
    getCashbackPercent().then(d => setCashbackPercent(d.cashback_percent ?? 0)).catch(() => {})
  }, [])

  const fetcher = useMemo(
    () =>
      ({ limit, offset }) =>
        account ? getFavoriteEvents({ limit, offset }) : Promise.resolve([]),
    [account],
  )

  const { items, loading, error, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    fetcher,
    [account?.account_id],
  )

  // Загруженные отсюда события — избранные по определению; помечаем без запроса
  useEffect(() => {
    if (items.length > 0) markFavorited(items.map(e => e.id))
  }, [items, markFavorited])

  // Прячем снятые с избранного в этой сессии без дополнительного запроса
  const displayed = items.filter((e) => favoriteIds.has(e.id))

  return (
    <div className={styles.page}>
      {!account && (
        <EmptyState icon={<RiHeartLine />} title="Войдите, чтобы видеть избранные события" />
      )}

      {account && loading && <CardGridSkeleton />}

      {account && !loading && error && (
        <div className={styles.error}>Ошибка: {error}</div>
      )}

      {account && !loading && !error && items.length === 0 && (
        <EmptyState
          icon={<RiHeartLine />}
          title="Нет избранных событий"
          actionLabel="Найти события"
          onAction={() => navigate('/events')}
        />
      )}

      {account && !loading && !error && displayed.length > 0 && (
        <div className={styles.grid}>
          {displayed.map((event) => (
            <EventCard
              key={event.id}
              event={event}
              from="favorites"
              isFav={favoriteIds.has(event.id)}
              onFavToggle={() => toggle(event.id)}
              cashbackPercent={cashbackPercent}
            />
          ))}
        </div>
      )}

      {account && !loading && !error && hasMore && (
        <ShowMoreButton onClick={loadMore} loading={loadingMore} />
      )}
    </div>
  )
}
