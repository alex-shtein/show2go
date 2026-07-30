/** Виджет публичного профиля организатора. */
import { useState, useEffect } from 'react'
import { useParams, useNavigate, useLocation } from 'react-router-dom'
import {
  RiVerifiedBadgeFill, RiMapPinLine, RiCalendarLine, RiBriefcase4Line,
} from 'react-icons/ri'
import { getOrganizerById } from '../../../../entities/organizer/api/user'
import { getEvents, getCashbackPercent } from '../../../../entities/event/api/user'
import { EventCard } from '../../../../entities/event'
import { UserAvatar } from '../../../../entities/user'
import { OrganizerCard } from '../../../../entities/organizer'
import { bannerStyle } from '../../../../shared/lib/bannerStyle'
import { CollapsibleText } from '../../../../shared/ui/CollapsibleText/CollapsibleText'
import { formatDateNumeric } from '../../../../shared/lib/dateUtils'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { OrganizerProfileSkeleton } from '../OrganizerProfileSkeleton/OrganizerProfileSkeleton'
import styles from './OrganizerProfile.module.css'

/* ─── Основной виджет ────────────────────────────────────────── */

export function OrganizerProfile() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { state: navState } = useLocation()
  const backTitle = navState?.from || 'Событие'

  const [organizer, setOrganizer] = useState(null)
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [cashbackPercent, setCashbackPercent] = useState(0)

  useEffect(() => {
    getCashbackPercent().then(d => setCashbackPercent(d.cashback_percent ?? 0)).catch(() => {})
  }, [])

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const [org, evts] = await Promise.all([
          getOrganizerById(id),
          getEvents({ organizer_id: id, limit: 50 }),
        ])
        if (cancelled) return
        setOrganizer(org)
        setEvents(evts)
      } catch (err) {
        if (!cancelled) setError(err.message || 'Не удалось загрузить профиль')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    load()
    return () => { cancelled = true }
  }, [id]) // eslint-disable-line react-hooks/exhaustive-deps

  if (loading) return <OrganizerProfileSkeleton />
  if (error) return <div className={styles.profileError}>{error}</div>
  if (!organizer) return null

  const fullName = [organizer.first_name, organizer.last_name].filter(Boolean).join(' ') || organizer.brand_name

  return (
    <div className={styles.page}>

      {/* Баннер */}
      <div className={styles.banner} style={bannerStyle(organizer.account_id)} />

      {/* Аватар */}
      <div className={styles.header}>
        <UserAvatar
          src={organizer.avatar_url}
          firstName={organizer.first_name}
          lastName={organizer.last_name}
          size={108}
          className={styles.avatar}
        />
      </div>

      {/* Имя / ник / бейдж */}
      <div className={styles.identity}>
        <div className={styles.name}>
          {fullName}
          <span className={styles.badge}>
            {organizer.is_verified ? <RiVerifiedBadgeFill /> : <RiBriefcase4Line />}
            {' '}Организатор
          </span>
        </div>
        {organizer.username && <div className={styles.username}>@{organizer.username}</div>}
      </div>

      {/* Личное bio */}
      {organizer.bio && <CollapsibleText text={organizer.bio} className={styles.bio} />}

      {/* Блок бренда */}
      <OrganizerCard
        brandName={organizer.brand_name}
        inn={organizer.inn}
        websiteUrl={organizer.website_url}
      />

      {/* Описание организатора */}
      {organizer.description && (
        <CollapsibleText text={organizer.description} className={`${styles.bio} ${styles.bioOrg}`} />
      )}

      {/* Мета */}
      <div className={styles.meta}>
        {organizer.location && (
          <span className={styles.metaItem}><RiMapPinLine /> {organizer.location}</span>
        )}
        {organizer.created_at && (
          <span className={styles.metaItem}>
            <RiCalendarLine /> {formatDateNumeric(organizer.created_at)}
          </span>
        )}
      </div>

      <div className={styles.divider} />

      {/* События */}
      <div className={styles.sectionHeaderWrap}>
        <div className={styles.sectionHeader}>
          События
        </div>
      </div>

      {events.length === 0 ? (
        <EmptyState title="Нет опубликованных событий" subtitle="Этот организатор ещё не создал событий" />
      ) : (
        <div className={styles.eventsGrid}>
          {events.map(event => <EventCard key={event.id} event={event} cashbackPercent={cashbackPercent} />)}
        </div>
      )}

    </div>
  )
}
