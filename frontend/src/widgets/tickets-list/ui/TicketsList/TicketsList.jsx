/** Сетка билетов пользователя (flip-карточки, подгрузка кнопкой «Показать ещё»).
 *  Порядок — как отдаёт сервер: по дате покупки, новые сверху. Без клиентской
 *  пересортировки, чтобы подгруженные порции дописывались в конец стабильно. */
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { RiTicketLine } from 'react-icons/ri'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { getMyTickets, getMyRefundRequests } from '../../../../entities/ticket/api/user'
import { getCashbackPercent } from '../../../../entities/event/api/user'
import { TicketCard } from '../../../../entities/ticket'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { CardGridSkeleton } from '../../../../shared/ui/Skeleton'
import styles from './TicketsList.module.css'

export function TicketsList() {
  const { account } = useAuth()
  const navigate = useNavigate()
  const [cashbackPercent, setCashbackPercent] = useState(0)
  // Карта ticket_id → статус активной заявки на возврат (для бейджа/кнопки).
  const [refundMap, setRefundMap] = useState({})
  const [refundReload, setRefundReload] = useState(0)

  useEffect(() => {
    getCashbackPercent().then(d => setCashbackPercent(d.cashback_percent ?? 0)).catch(() => {})
  }, [])

  useEffect(() => {
    if (!account) return
    getMyRefundRequests()
      .then(list => {
        const map = {}
        // список отсортирован по дате desc — берём первый (самый свежий) статус на билет
        for (const r of list) if (!(r.ticket_id in map)) map[r.ticket_id] = r.status
        setRefundMap(map)
      })
      .catch(() => {})
  }, [account?.id, refundReload])

  const { items: tickets, loading, error, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    account
      ? ({ limit, offset }) => getMyTickets({ limit, offset })
      : () => Promise.resolve([]),
    [account?.id],
  )

  if (!account) {
    return (
      <div className="app-main-body">
        <EmptyState icon={<RiTicketLine />} title="Войдите, чтобы видеть билеты" />
      </div>
    )
  }

  return (
    <div className="app-main-body">
      {loading && <CardGridSkeleton />}

      {!loading && (
        <div className={styles.body}>
          {tickets.length === 0 && !error && (
            <EmptyState
              icon={<RiTicketLine />}
              title="Билетов пока нет"
              actionLabel="Найти события"
              onAction={() => navigate('/events')}
            />
          )}

          {error && (
            <div className={styles.empty}>Ошибка загрузки билетов</div>
          )}

          {tickets.length > 0 && (
            <div className={styles.grid}>
              {tickets.map((t) => (
                <TicketCard
                  key={t.id}
                  ticket={t}
                  event={t.event}
                  cashbackPercent={cashbackPercent}
                  refundStatus={refundMap[t.id]}
                  onRefundRequested={() => setRefundReload(k => k + 1)}
                />
              ))}
            </div>
          )}

          {hasMore && <ShowMoreButton onClick={loadMore} loading={loadingMore} />}
        </div>
      )}
    </div>
  )
}
