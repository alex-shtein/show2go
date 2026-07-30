/** Виджет страницы профиля пользователя (баннер, аватар, табы, события, посещённые). */
import { useState, useEffect, useRef } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import {
  RiMapPinLine, RiCalendarLine, RiVerifiedBadgeFill,
  RiTicket2Line,
} from 'react-icons/ri'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { getMe } from '../../../../entities/user/api/user'
import { UserAvatar } from '../../../../entities/user'
import { getMyOrganizer } from '../../../../entities/organizer/api/user'
import { getCashbackPercent } from '../../../../entities/event/api/user'
import { OrganizerCard } from '../../../../entities/organizer'
import { eventPosterStyle } from '../../../../shared/lib/posterGradient'
import { bannerStyle } from '../../../../shared/lib/bannerStyle'
import { CollapsibleText } from '../../../../shared/ui/CollapsibleText/CollapsibleText'
import { formatDateShort, formatDateNumeric } from '../../../../shared/lib/dateUtils'
import { getMyTickets } from '../../../../entities/ticket/api/user'
import { getEvent } from '../../../../entities/event/api/user'
import { MyEventsSection } from '../../../my-events'
import { ProfileSkeleton } from '../ProfileSkeleton/ProfileSkeleton'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { Tabs } from '../../../../shared/ui/Tabs'
import styles from './ProfileOverview.module.css'

/* ─── Секция посещённых событий ─────────────────────────────── */

function AttendedTile({ event, cashbackPercent = 0 }) {
  const navigate = useNavigate()
  const style = eventPosterStyle(event)

  return (
    <div className={styles.attendedCard} onClick={() => navigate(`/events/${event.id}`, { state: { from: 'tickets' } })}>
      <div className={styles.attendedBannerWrap}>
        <div className={styles.attendedBanner} style={style} />
      </div>
      <div className={styles.attendedInfo}>
        <div className={styles.attendedTitle}>{event.title}</div>
        {(event.categories?.length > 0 || event.age_restriction || cashbackPercent > 0) && (
          <div className={styles.attendedCats}>
            {event.categories?.slice(0, 1).map(cat => (
              <span key={cat} className={styles.attendedCat}>{cat}</span>
            ))}
            {event.age_restriction && (
              <span className={styles.attendedAgeBadge}>{event.age_restriction}</span>
            )}
            {cashbackPercent > 0 && (
              <span className={styles.attendedCashbackBadge}>{cashbackPercent}% кэшбэк</span>
            )}
          </div>
        )}
        {event.starts_at && (
          <div className={styles.attendedDate}>
            <RiCalendarLine /> {formatDateShort(event.starts_at)}
          </div>
        )}
        {(event.city || event.venue_address) && (
          <div className={styles.attendedDate}>
            <RiMapPinLine />
            <span className={styles.metaText}>{[event.city, event.venue_address].filter(Boolean).join(', ')}</span>
          </div>
        )}
      </div>
    </div>
  )
}

function AttendedSection({ active, cashbackPercent = 0 }) {
  const [events, setEvents] = useState(null)

  useEffect(() => {
    if (!active) return
    let cancelled = false

    async function load() {
      try {
        const tickets = await getMyTickets({ limit: 200 })
        const used = (Array.isArray(tickets) ? tickets : []).filter(t => t.is_used)
        const ids = [...new Set(used.map(t => t.event_id))]
        if (!ids.length) { if (!cancelled) setEvents([]); return }
        const settled = await Promise.allSettled(ids.map(id => getEvent(id)))
        if (cancelled) return
        setEvents(
          settled.filter(r => r.status === 'fulfilled').map(r => r.value)
        )
      } catch {
        if (!cancelled) setEvents([])
      }
    }
    load()
    return () => { cancelled = true }
  }, [active]) // eslint-disable-line react-hooks/exhaustive-deps

  if (events === null) {
    return <div className={styles.sectionLoading}>Загружаем посещённые…</div>
  }

  if (!events.length) {
    return (
      <EmptyState
        icon={<RiTicket2Line />}
        title="Пока нет посещённых событий"
        subtitle="Купи билет и используй его — оно появится здесь"
      />
    )
  }

  return (
    <div className={styles.attendedGrid}>
      {events.map(e => <AttendedTile key={e.id} event={e} cashbackPercent={cashbackPercent} />)}
    </div>
  )
}

/* ─── Основной виджет ────────────────────────────────────────── */

export function ProfileOverview() {
  const { account } = useAuth()
  const isOrganizer = account?.is_organizer ?? false
  const [profile, setProfile] = useState(null)
  const [organizerData, setOrganizerData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [eventsReloadKey, setEventsReloadKey] = useState(0)
  const [tab, setTab] = useState('events')
  const [cashbackPercent, setCashbackPercent] = useState(0)

  useEffect(() => {
    getCashbackPercent().then(d => setCashbackPercent(d.cashback_percent ?? 0)).catch(() => {})
  }, [])
  const bodyRef = useRef(null)
  const location = useLocation()

  useEffect(() => {
    getMe()
      .then(async p => {
        setProfile(p)
        if (isOrganizer) {
          try { setOrganizerData(await getMyOrganizer()) } catch {}
        }
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!isOrganizer) return
    setEventsReloadKey(k => k + 1)
  }, [location.key]) // eslint-disable-line react-hooks/exhaustive-deps

  const fullName = profile ? `${profile.first_name} ${profile.last_name}` : 'Профиль'

  return (
    <div className="app-main-body" ref={bodyRef}>
      {loading && <ProfileSkeleton />}
      {error && <div className={styles.profileError}>{error}</div>}

      {profile && (
        <div className={styles.page}>

          {/* Баннер */}
          <div className={styles.banner} style={bannerStyle(account?.account_id)} />

          {/* Аватар (редактирование профиля — в меню в шапке) */}
          <div className={styles.header}>
            <UserAvatar src={profile.avatar_url} firstName={profile.first_name} lastName={profile.last_name} size={108} className={styles.avatar} />
          </div>

          {/* Имя / ник / бейдж */}
          <div className={styles.identity}>
            <div className={styles.name}>
              {fullName}
              {isOrganizer && (
                <span className={styles.badge}><RiVerifiedBadgeFill /> Организатор</span>
              )}
            </div>
            <div className={styles.username}>@{profile.username}</div>
          </div>

          {/* Bio */}
          {profile.bio && <CollapsibleText text={profile.bio} className={styles.bio} />}

          {/* Блок бренда для организатора */}
          {isOrganizer && organizerData && (
            <OrganizerCard
              brandName={organizerData.brand_name}
              inn={organizerData.inn}
              websiteUrl={organizerData.website_url}
              logoUrl={organizerData.logo_url}
            />
          )}

          {/* Описание организатора */}
          {isOrganizer && organizerData?.description && (
            <CollapsibleText text={organizerData.description} className={`${styles.bio} ${styles.bioOrg}`} />
          )}

          {/* Мета */}
          <div className={styles.meta}>
            {profile.location && (
              <span className={styles.metaItem}><RiMapPinLine /> {profile.location}</span>
            )}
<span className={styles.metaItem}>
              <RiCalendarLine /> {formatDateNumeric(profile.created_at)}
            </span>
          </div>

          <div className={styles.divider} />

          {/* Табы для организатора / секция посещённых для обычного пользователя */}
          {isOrganizer ? (
            <>
              <Tabs
                tabs={[
                  { key: 'events', label: 'Мои события', icon: <RiCalendarLine /> },
                  { key: 'attended', label: 'Посещённые', icon: <RiTicket2Line /> },
                ]}
                value={tab}
                onChange={setTab}
              />
              {tab === 'events' && <MyEventsSection reloadKey={eventsReloadKey} />}
              {tab === 'attended' && (
                <AttendedSection
                  active={tab === 'attended'}
                  cashbackPercent={cashbackPercent}
                />
              )}
            </>
          ) : (
            <>
              <div className={styles.sectionHeaderWrap}>
                <div className={styles.sectionHeader}>
                  Посещённые события
                </div>
              </div>
              <AttendedSection active cashbackPercent={cashbackPercent} />
            </>
          )}

        </div>
      )}

    </div>
  )
}
