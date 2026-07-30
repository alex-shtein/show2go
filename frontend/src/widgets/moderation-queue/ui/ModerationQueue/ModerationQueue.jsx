/** Очередь модерации событий с табами «На рассмотрении» / «История». */
import { useState, useEffect } from 'react'
import {
  RiShieldCheckLine,
  RiCloseLine,
  RiCalendarLine,
  RiMapPinLine,
  RiEyeLine,
  RiTicketLine,
  RiHistoryLine,
  RiTimeLine,
  RiUserLine,
  RiArrowDownSLine,
} from 'react-icons/ri'
import { getPendingEvents, getEventModerationHistory } from '../../../../entities/event/api/admin'
import { getCashbackPercent } from '../../../../entities/wallet/api/admin'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { getOrganizerById } from '../../../../entities/organizer/api/user'
import { PhotoCarousel } from '../../../../entities/event'
import { ModerationControls } from '../../../../features/moderate-event'
import { posterGradient } from '../../../../shared/lib/posterGradient'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { Tabs } from '../../../../shared/ui/Tabs'
import { CardGridSkeleton } from '../../../../shared/ui/Skeleton'
import { formatDateTime, formatDateTimeShort, formatTicketPrice } from '../../../../shared/lib/dateUtils'
import styles from './ModerationQueue.module.css'

const MOD_TYPE = {
  create: { label: 'Создание',  color: 'rgba(0,186,124,0.82)', text: '#fff' },
  update: { label: 'Изменение', color: 'rgba(59,130,246,0.82)', text: '#fff' },
}

const badgeStyle = {
  display: 'inline-flex',
  alignItems: 'center',
  padding: '3px 10px',
  borderRadius: 20,
  fontSize: 12,
  fontWeight: 600,
  background: 'rgba(255,255,255,0.06)',
  color: 'var(--text-muted)',
  border: '1px solid var(--border)',
}

const DIFF_LABELS = {
  title:          'Название',
  description:    'Описание',
  categories:     'Категории',
  venue_address:  'Адрес',
  city:           'Город',
  starts_at:      'Дата',
  poster_urls:    'Постеры',
  age_restriction:'Возраст',
  cashback_percent:'Кэшбэк',
}

function formatDiffValue(key, value) {
  if (value === null || value === undefined) return '—'
  if (key === 'starts_at') return formatDateTime(value)
  if (key === 'ticket_price') return formatTicketPrice(value)
  if (key === 'cashback_percent') return `${value}%`
  if (key === 'categories') return Array.isArray(value) ? value.join(', ') || '—' : String(value)
  if (key === 'poster_urls') return Array.isArray(value) ? `${value.length} фото` : String(value)
  if (key === 'description') return String(value)
  return String(value)
}

function getChangedEntries(event) {
  const pending = event.pending_data
  if (!pending || event.moderation_type !== 'update') return []
  return Object.entries(pending).filter(([key, newVal]) => {
    if (!DIFF_LABELS[key]) return false
    return JSON.stringify(event[key]) !== JSON.stringify(newVal)
  })
}

const TIER_FIELD_LABELS = { name: 'название', description: 'описание', price: 'цена', total: 'кол-во', is_open: 'продажи' }

function formatTierField(key, value) {
  if (value === null || value === undefined || value === '') return '—'
  if (key === 'price') return formatTicketPrice(value)
  if (key === 'is_open') return value ? 'открыты' : 'закрыты'
  return String(value)
}

function EventDiff({ event }) {
  const entries = getChangedEntries(event)
  const pending = event.pending_data || {}
  const isUpdate = event.moderation_type === 'update'
  const tiersAdd = isUpdate ? (pending.tiers_to_add || []) : []
  const tiersUpd = isUpdate ? (pending.tiers_to_update || []) : []
  if (!entries.length && !tiersAdd.length && !tiersUpd.length) return null

  const curTier = (id) => (event.tiers || []).find((t) => String(t.id) === String(id))

  return (
    <div className={styles.diff}>
      <div className={styles.diffHeader}>Предлагаемые изменения</div>

      {entries.map(([key, newVal]) => (
        <div key={key} className={styles.diffField}>
          <div className={styles.diffLabel}>{DIFF_LABELS[key]}</div>
          <div className={styles.diffRemove}>− {formatDiffValue(key, event[key])}</div>
          <div className={styles.diffAdd}>+ {formatDiffValue(key, newVal)}</div>
        </div>
      ))}

      {tiersAdd.map((t, i) => (
        <div key={`add-${i}`} className={styles.diffField}>
          <div className={styles.diffLabel}>Новый тариф</div>
          <div className={styles.diffAdd}>+ {t.name} — {formatTicketPrice(t.price)}, {t.total} мест{t.description ? ` · ${t.description}` : ''}</div>
        </div>
      ))}

      {tiersUpd.map((u, i) => {
        const cur = curTier(u.tier_id)
        const changed = ['name', 'description', 'price', 'total', 'is_open'].filter((k) => u[k] !== null && u[k] !== undefined)
        if (!changed.length) return null
        return (
          <div key={`upd-${i}`} className={styles.diffField}>
            <div className={styles.diffLabel}>Тариф «{cur?.name ?? 'тариф'}»</div>
            {changed.map((k) => (
              <div key={k}>
                <div className={styles.diffRemove}>− {TIER_FIELD_LABELS[k]}: {cur ? formatTierField(k, cur[k]) : '—'}</div>
                <div className={styles.diffAdd}>+ {TIER_FIELD_LABELS[k]}: {formatTierField(k, u[k])}</div>
              </div>
            ))}
          </div>
        )
      })}
    </div>
  )
}

function tiersLabel(tiers) {
  if (!tiers?.length) return '—'
  if (tiers.length === 1) return formatTicketPrice(tiers[0].price)
  const prices = tiers.map(t => Number(t.price))
  const min = Math.min(...prices), max = Math.max(...prices)
  return min === max ? formatTicketPrice(min) : `от ${formatTicketPrice(min)}`
}

/** Строка тарифа в предпросмотре: цена + количество мест, описание — по стрелке. */
function TierRow({ tier }) {
  const [open, setOpen] = useState(false)
  return (
    <button
      type="button"
      onClick={() => setOpen(o => !o)}
      style={{ display: 'block', width: '100%', textAlign: 'left', background: 'var(--bg-input)', border: 'none', borderRadius: 10, padding: '8px 12px', cursor: 'pointer' }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, minWidth: 0 }}>
          <RiArrowDownSLine style={{ flexShrink: 0, fontSize: 18, color: 'var(--text-muted)', transform: open ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s' }} />
          <div style={{ fontWeight: 700, fontSize: 13, color: 'var(--text-h)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{tier.name}</div>
        </div>
        <div style={{ textAlign: 'right', flexShrink: 0 }}>
          <div style={{ fontWeight: 800, color: 'var(--accent)', fontSize: 15 }}>{formatTicketPrice(tier.price)}</div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{tier.total} мест</div>
        </div>
      </div>
      {open && (
        <div style={{ marginTop: 8, fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.5, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
          {tier.description ? tier.description : 'Описание не указано'}
        </div>
      )}
    </button>
  )
}

function EventPreviewModal({ event, onClose, cashbackPercent }) {
  const effectiveCashback = event.cashback_percent ?? cashbackPercent ?? 0
  const [brandName, setBrandName] = useState(null)

  useEffect(() => {
    if (event.organizer_id) {
      getOrganizerById(event.organizer_id)
        .then(org => setBrandName(org.brand_name ?? null))
        .catch(() => {})
    }
  }, [event.organizer_id])

  return (
    <div className={styles.previewOverlay} onClick={onClose}>
      <div className={styles.previewModal} onClick={e => e.stopPropagation()}>
        <button className={styles.previewClose} onClick={onClose}><RiCloseLine /></button>

        <PhotoCarousel
          urls={event.pending_data?.poster_urls ?? event.poster_urls ?? []}
          eventId={event.id}
          title={event.title}
        />

        <div style={{ padding: '14px 16px 0', display: 'flex', flexDirection: 'column', gap: 12 }}>
          <h2 style={{ fontSize: 20, fontWeight: 800, color: 'var(--text-h)', lineHeight: 1.25, margin: 0, textAlign: 'center', wordBreak: 'break-word' }}>
            {event.title}
          </h2>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 4, alignItems: 'center' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: 6, color: 'var(--text-muted)', fontSize: 13 }}>
              <RiCalendarLine /> {formatDateTime(event.starts_at)}
            </span>
            <div className={styles.addrMeta}>
              {[event.city, event.venue_address].filter(Boolean).map((part, i, arr) => (
                <span key={i} className={styles.addrPart}>
                  {i === 0 && <RiMapPinLine />}
                  {part}{i < arr.length - 1 ? ',' : ''}
                </span>
              ))}
            </div>
          </div>

          {((event.categories?.length > 0) || event.age_restriction || effectiveCashback > 0 || brandName) && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, justifyContent: 'center' }}>
              {(event.categories || []).map(cat => <span key={cat} style={badgeStyle}>{cat}</span>)}
              {event.age_restriction && <span style={badgeStyle}>{event.age_restriction}</span>}
              {effectiveCashback > 0 && (
                <span style={{ ...badgeStyle, background: 'rgba(74,222,128,0.12)', color: '#4ade80', borderColor: 'rgba(74,222,128,0.25)' }}>
                  {effectiveCashback}% кэшбэк
                </span>
              )}
              {brandName && (
                <span style={{ ...badgeStyle, borderColor: 'rgba(124,58,237,0.5)', color: 'var(--accent, #7c3aed)', background: 'rgba(124,58,237,0.1)' }}>
                  {brandName}
                </span>
              )}
            </div>
          )}

          <EventDiff event={event} />

          {event.description && (
            <div style={{ background: 'var(--bg-input)', borderRadius: 10, padding: '12px 14px', color: 'var(--text)', lineHeight: 1.6, fontSize: 13, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
              {event.description}
            </div>
          )}

          {event.tiers?.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {event.tiers.map(t => <TierRow key={t.id} tier={t} />)}
            </div>
          )}
          <div style={{ paddingBottom: 16 }} />
        </div>
      </div>
    </div>
  )
}

function EventModerationCard({ event, onApprove, onReject, onPreview }) {
  const typeInfo = MOD_TYPE[event.moderation_type] || MOD_TYPE.create
  const displayPosters = event.pending_data?.poster_urls ?? event.poster_urls ?? []
  const coverStyle = displayPosters[0]
    ? { backgroundImage: `url(${displayPosters[0]})` }
    : { background: posterGradient(event.id) }

  const priceLabel = tiersLabel(event.tiers)
  const totalLeft = event.tiers?.reduce((s, t) => s + t.left, 0) ?? 0
  const totalAll = event.tiers?.reduce((s, t) => s + t.total, 0) ?? 0

  return (
    <div className={styles.card}>
      <div className={styles.cardCover} style={coverStyle}>
        <span className={styles.typeBadge} style={{ background: typeInfo.color, color: typeInfo.text }}>{typeInfo.label}</span>
        <span className={styles.priceBadge}>{priceLabel}</span>
        <span className={styles.ticketsStat}><RiTicketLine /> {totalAll - totalLeft} / {totalAll}</span>
      </div>
      <div className={styles.cardBody}>
        <h2 className={styles.cardTitle}>{event.title}</h2>
        <ul className={styles.metaList}>
          <li className={styles.metaItem}><RiCalendarLine /> {formatDateTimeShort(event.starts_at)}</li>
          {(event.city || event.venue_address) && (
            <li className={styles.metaItem}><RiMapPinLine /> {event.city}{event.venue_address ? `, ${event.venue_address}` : ''}</li>
          )}
        </ul>
      </div>
      <ModerationControls
        eventId={event.id}
        onApprove={onApprove}
        onReject={onReject}
        onPreview={() => onPreview(event)}
      />
    </div>
  )
}

function HistoryCard({ event, onPreview }) {
  const isApproved = event.moderation_status === 'approved'
  const displayPosters = event.poster_urls ?? []
  const coverStyle = displayPosters[0]
    ? { backgroundImage: `url(${displayPosters[0]})` }
    : { background: posterGradient(event.id) }

  return (
    <div className={`${styles.card} ${styles.cardHistory} ${isApproved ? styles.cardApproved : styles.cardRejected}`}>
      <div className={`${styles.cardCover} ${styles.cardCoverHistory}`} style={coverStyle}>
        {event.moderation_type && (
          <span className={styles.typeBadge} style={{ background: MOD_TYPE[event.moderation_type]?.color, color: '#fff' }}>
            {MOD_TYPE[event.moderation_type]?.label}
          </span>
        )}
        <span className={`${styles.verdictOverlay} ${isApproved ? styles.verdictApproved : styles.verdictRejected}`}>
          {isApproved ? <><RiShieldCheckLine /> Одобрено</> : <><RiCloseLine /> Отклонено</>}
        </span>
      </div>

      <div className={styles.cardBody}>
        <h2 className={styles.cardTitle}>{event.title}</h2>
        <ul className={styles.metaList}>
          {event.starts_at && (
            <li className={styles.metaItem}><RiCalendarLine /> {formatDateTimeShort(event.starts_at)}</li>
          )}
          {(event.city || event.venue_address) && (
            <li className={styles.metaItem}><RiMapPinLine /> {event.city}{event.venue_address ? `, ${event.venue_address}` : ''}</li>
          )}
        </ul>
      </div>

      <div className={styles.reviewer}>
        <span className={styles.reviewerName}>
          <RiUserLine />
          {event.reviewed_by_username
            ? <strong>@{event.reviewed_by_username}</strong>
            : <em style={{ opacity: 0.55 }}>Неизвестно</em>
          }
        </span>
        <span className={styles.reviewerDate}>
          <RiTimeLine /> {formatDateTimeShort(event.reviewed_at)}
        </span>
      </div>

      {!isApproved && event.rejection_reason && (
        <div className={styles.rejectionReason}>«{event.rejection_reason}»</div>
      )}

      <div className={styles.cardActions}>
        <button className={`${styles.btn} ${styles.btnPreview}`} onClick={() => onPreview(event)}>
          <RiEyeLine /> Предпросмотр
        </button>
      </div>
    </div>
  )
}

const MOD_TABS = (pendingCount, historyCount) => [
  { key: 'pending', label: 'На рассмотрении', icon: <RiTimeLine /> },
  { key: 'history', label: 'История', icon: <RiHistoryLine /> },
]

function PendingTab({ reloadKey, onApprove, onReject, onPreview, onCountChange }) {
  const { items, loading, error, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    ({ limit, offset }) => getPendingEvents({ limit, offset }),
    [reloadKey],
  )

  useEffect(() => { onCountChange(items.length) }, [items.length]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      {loading && <CardGridSkeleton count={6} />}
      {error && <div className={styles.error}>{error}</div>}
      {!loading && !error && items.length === 0 && (
        <EmptyState icon={<RiShieldCheckLine />} title="Нет событий на модерации" />
      )}
      {!loading && !error && items.length > 0 && (
        <div className={styles.grid}>
          {items.map(e => (
            <EventModerationCard
              key={e.id}
              event={e}
              onApprove={onApprove}
              onReject={onReject}
              onPreview={onPreview}
            />
          ))}
        </div>
      )}
      {!loading && !error && hasMore && <ShowMoreButton onClick={loadMore} loading={loadingMore} />}
    </>
  )
}

function HistoryTab({ reloadKey, onPreview, onCountChange }) {
  const { items, loading, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    ({ limit, offset }) => getEventModerationHistory({ limit, offset }),
    [reloadKey],
  )

  useEffect(() => { onCountChange(items.length) }, [items.length]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      {loading && <CardGridSkeleton count={6} />}
      {!loading && items.length === 0 && (
        <EmptyState icon={<RiHistoryLine />} title="История пуста" />
      )}
      {!loading && items.length > 0 && (
        <div className={styles.grid}>
          {items.map(e => (
            <HistoryCard key={e.id} event={e} onPreview={onPreview} />
          ))}
        </div>
      )}
      {!loading && hasMore && <ShowMoreButton onClick={loadMore} loading={loadingMore} />}
    </>
  )
}

export function ModerationQueue() {
  const [tab, setTab] = useState('pending')
  const [pendingReloadKey, setPendingReloadKey] = useState(0)
  const [historyReloadKey, setHistoryReloadKey] = useState(0)
  const [pendingCount, setPendingCount] = useState(0)
  const [historyCount, setHistoryCount] = useState(0)
  const [previewEvent, setPreviewEvent] = useState(null)
  const [cashbackPercent, setCashbackPercent] = useState(0)

  useEffect(() => {
    getCashbackPercent().then(d => setCashbackPercent(d.cashback_percent ?? 0)).catch(() => {})
  }, [])

  function handleApprove() {
    setPendingReloadKey(k => k + 1)
    setHistoryReloadKey(k => k + 1)
  }

  function handleReject() {
    setPendingReloadKey(k => k + 1)
    setHistoryReloadKey(k => k + 1)
  }

  return (
    <>
      <div className="app-main-body">
        <Tabs tabs={MOD_TABS(pendingCount, historyCount)} value={tab} onChange={setTab} />

        <div style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: 16 }}>
          {tab === 'pending' && (
            <PendingTab
              reloadKey={pendingReloadKey}
              onApprove={handleApprove}
              onReject={handleReject}
              onPreview={setPreviewEvent}
              onCountChange={setPendingCount}
            />
          )}
          {tab === 'history' && (
            <HistoryTab
              reloadKey={historyReloadKey}
              onPreview={setPreviewEvent}
              onCountChange={setHistoryCount}
            />
          )}
        </div>
      </div>

      {previewEvent && (
        <EventPreviewModal
          event={previewEvent}
          onClose={() => setPreviewEvent(null)}
          cashbackPercent={cashbackPercent}
        />
      )}
    </>
  )
}

