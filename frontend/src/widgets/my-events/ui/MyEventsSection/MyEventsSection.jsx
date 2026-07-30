/** Виджет «Мои события» — список событий организатора с бесконечной прокруткой. */
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { RiAddLine, RiCalendarLine, RiMapPinLine, RiQrScanLine, RiTicketLine } from 'react-icons/ri'
import { getMyEvents, getCashbackPercent } from '../../../../entities/event/api/user'
import { tierPriceLabel, tierTotals } from '../../../../entities/event'
import { eventPosterStyle } from '../../../../shared/lib/posterGradient'
import { formatDateShort } from '../../../../shared/lib/dateUtils'
import { QrScannerModal } from '../../../../features/scan-ticket'
import { Tooltip } from '../../../../shared/ui/Tooltip'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { Skeleton } from '../../../../shared/ui/Skeleton'
import styles from './MyEventsSection.module.css'

const BADGE_KEYS = {
  canceled: 'badgeCanceled',
  pending:  'badgePending',
  approved: 'badgeApproved',
  rejected: 'badgeRejected',
  published:'badgePublished',
  draft:    'badgeDraft',
}

function getBadge(event) {
  if (event.status === 'canceled') return { label: 'Отменено', key: BADGE_KEYS.canceled }
  if (event.status === 'published') {
    if (event.moderation_status === 'pending_review') return { label: 'На проверке', key: BADGE_KEYS.pending }
    if (event.moderation_status === 'rejected')       return { label: 'Отклонено',   key: BADGE_KEYS.rejected }
    return { label: 'Опубликовано', key: BADGE_KEYS.published }
  }
  if (event.moderation_status === 'pending_review') return { label: 'На проверке', key: BADGE_KEYS.pending }
  if (event.moderation_status === 'rejected')       return { label: 'Отклонено',   key: BADGE_KEYS.rejected }
  return { label: 'На проверке', key: BADGE_KEYS.pending }
}

function MyEventCard({ event, onScan, cashbackPercent = 0 }) {
  const navigate = useNavigate()
  const badge = getBadge(event)
  const bannerStyle = eventPosterStyle(event)

  return (
    <div className={styles.card} onClick={() => navigate(`/events/my/${event.id}/edit`)}>
      <div className={styles.bannerWrap}>
        <div className={styles.banner} style={bannerStyle} />
        <div className={styles.bannerPrice}>
          {tierPriceLabel(event.tiers)}
        </div>
        <div className={styles.ticketsStat}>
          <RiTicketLine />
          {(() => { const t = tierTotals(event.tiers); return `${t.total - t.left} / ${t.total}` })()}
        </div>
        {badge.key === BADGE_KEYS.published && (
          <Tooltip text="Сканировать билеты">
            <button
              className={styles.scanBtn}
              onClick={e => { e.stopPropagation(); onScan(event) }}
            >
              <RiQrScanLine />
            </button>
          </Tooltip>
        )}
      </div>

      <span className={`${styles.badge} ${styles[badge.key]}`}>{badge.label}</span>

      <div className={styles.info}>
        <div className={styles.title}>{event.title}</div>
        {(event.categories?.length > 0 || event.age_restriction || cashbackPercent > 0) && (
          <div className={styles.infoBadges}>
            {event.categories?.slice(0, 1).map(cat => (
              <span key={cat} className={styles.cat}>{cat}</span>
            ))}
            {event.age_restriction && (
              <span className={styles.ageBadge}>{event.age_restriction}</span>
            )}
            {cashbackPercent > 0 && (
              <span className={styles.cashbackBadge}>{cashbackPercent}% кэшбэк</span>
            )}
          </div>
        )}
        <div className={styles.date}>
          <RiCalendarLine />
          {formatDateShort(event.starts_at)}
        </div>
        {(event.city || event.venue_address) && (
          <div className={styles.date}>
            <RiMapPinLine />
            <span className={styles.metaText}>{event.city}{event.venue_address ? `, ${event.venue_address}` : ''}</span>
          </div>
        )}
      </div>
    </div>
  )
}

export function MyEventsSection({ reloadKey }) {
  const navigate = useNavigate()
  const [scanningEvent, setScanningEvent] = useState(null)
  const [cashbackPercent, setCashbackPercent] = useState(0)

  useEffect(() => {
    getCashbackPercent().then(d => setCashbackPercent(d.cashback_percent ?? 0)).catch(() => {})
  }, [])

  const { items: events, loading, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    ({ limit, offset }) => getMyEvents({ limit, offset }),
    [reloadKey],
  )

  return (
    <div className={styles.section}>
      <div className={styles.grid}>
        <button
          className={`${styles.card} ${styles.cardNew}`}
          onClick={() => navigate('/events/create')}
        >
          <div className={styles.cardNewBanner}>
            <RiAddLine />
          </div>
          <div className={styles.cardNewInfo}>
            <div className={`${styles.cardNewLine} ${styles.cardNewLineTitle}`} />
            <div className={`${styles.cardNewLine} ${styles.cardNewLineDate}`} />
          </div>
        </button>
        {loading && Array.from({ length: 5 }).map((_, i) => (
          <div key={`sk-${i}`} className={styles.card} style={{ cursor: 'default' }}>
            <Skeleton className={styles.bannerWrap} radius={0} />
            <div className={styles.info}>
              <Skeleton width="80%" height={13} radius={6} />
              <Skeleton width="50%" height={11} radius={6} />
            </div>
          </div>
        ))}
        {!loading && events.map(e => (
          <MyEventCard key={e.id} event={e} onScan={setScanningEvent} cashbackPercent={cashbackPercent} />
        ))}
      </div>

      {!loading && hasMore && <ShowMoreButton onClick={loadMore} loading={loadingMore} />}

      {scanningEvent && (
        <QrScannerModal event={scanningEvent} onClose={() => setScanningEvent(null)} />
      )}
    </div>
  )
}
