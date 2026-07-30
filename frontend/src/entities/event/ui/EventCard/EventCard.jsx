/** Карточка одного события. Presentational — не обращается к контекстам напрямую. */
import { useNavigate } from 'react-router-dom'
import { RiCalendarLine, RiMapPinLine, RiHeartLine, RiHeartFill } from 'react-icons/ri'
import { eventPosterStyle } from '../../../../shared/lib/posterGradient'
import { formatDateShort, isPastEvent } from '../../../../shared/lib/dateUtils'
import { tierPriceLabel } from '../../lib/tiers'
import styles from './EventCard.module.css'

/**
 * @param {{ event: object, from?: string, isFav?: boolean, onFavToggle?: function, cashbackPercent?: number }} props
 */
export function EventCard({ event, from = 'events', isFav = false, onFavToggle, cashbackPercent = 0 }) {
  const navigate = useNavigate()

  const bannerStyle = eventPosterStyle(event)

  const priceLabel = tierPriceLabel(event.tiers)

  function handleFav(e) {
    e.stopPropagation()
    onFavToggle?.(event.id)
  }

  return (
    <div className={styles.card} onClick={() => navigate(`/events/${event.id}`, { state: { from } })}>

      <div className={styles.cover}>
        <div className={styles.coverBg} style={bannerStyle} />
        <div className={styles.coverGradient} />
        <div className={styles.priceBadge}>{priceLabel}</div>
        {onFavToggle && !isPastEvent(event) && (
          <button
            className={`${styles.fav}${isFav ? ` ${styles.favActive}` : ''}`}
            onClick={handleFav}
          >
            {isFav ? <RiHeartFill /> : <RiHeartLine />}
          </button>
        )}
      </div>

      <div className={styles.body}>
        <h2 className={styles.title}>{event.title}</h2>
        {(event.categories?.length > 0 || event.age_restriction || cashbackPercent > 0) && (
          <div className={styles.cats}>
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
        <ul className={styles.metaList}>
          <li className={styles.metaItem}>
            <RiCalendarLine />
            {formatDateShort(event.starts_at)}
          </li>
          {(event.venue_address || event.city) && (
            <li className={styles.metaItem}>
              <RiMapPinLine />
              <span className={styles.metaText}>{event.city}{event.venue_address ? `, ${event.venue_address}` : ''}</span>
            </li>
          )}
        </ul>
      </div>

    </div>
  )
}
