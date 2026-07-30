/** Полное отображение события с кнопкой покупки. */
import { useState, useEffect } from 'react'
import { useParams, useNavigate, useLocation } from 'react-router-dom'
import { RiCalendarLine, RiMapPinLine } from 'react-icons/ri'
import { getEvent, getCashbackPercent } from '../../../../entities/event/api/user'
import { getOrganizerById } from '../../../../entities/organizer/api/user'
import { PhotoCarousel, isTierAvailable, tierPriceLabel } from '../../../../entities/event'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { useFavorites } from '../../../../features/add-to-favorites'
import { TierPickerModal, PurchaseModal } from '../../../../features/purchase-ticket'
import { Header } from '../../../header'
import { EventDetailSkeleton } from '../EventDetailSkeleton/EventDetailSkeleton'
import { formatDateTime, isPastEvent } from '../../../../shared/lib/dateUtils'
import styles from './EventDetail.module.css'

const pageStyle = { width: '100%', maxWidth: 860, margin: '0 auto', padding: '24px' }
const metaStyle = { display: 'flex', alignItems: 'center', gap: 6, color: 'var(--text-muted)', fontSize: 14 }
const badgeStyle = {
  display: 'inline-flex', alignItems: 'center', padding: '3px 10px',
  borderRadius: 20, fontSize: 13, fontWeight: 600,
  background: 'transparent', color: 'var(--text-muted)', border: '1px solid var(--bg-input)',
}

const FROM_CONFIG = {
  favorites: { title: 'Избранное', backPath: '/favorites' },
  tickets:   { title: 'Билеты',    backPath: '/tickets' },
  events:    { title: 'События',   backPath: '/events' },
}

export function EventDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { state: navState } = useLocation()
  const { account } = useAuth()
  const { favoriteIds, check, toggle } = useFavorites()

  const { title: headerTitle, backPath } = FROM_CONFIG[navState?.from] ?? FROM_CONFIG.events
  const goBack = () => window.history.length > 1 ? navigate(-1) : navigate(backPath)

  const [event, setEvent] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [cashbackPercent, setCashbackPercent] = useState(0)
  const [organizer, setOrganizer] = useState(null)
  const [successMsg, setSuccessMsg] = useState(null)
  const [pickerOpen, setPickerOpen] = useState(false)   // шаг 1: выбор тарифа
  const [payTier, setPayTier] = useState(null)          // шаг 2: оплата выбранного

  useEffect(() => {
    getEvent(id)
      .then(ev => {
        setEvent(ev)
        if (ev.organizer_id) getOrganizerById(ev.organizer_id).then(setOrganizer).catch(() => {})
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
    getCashbackPercent().then(data => setCashbackPercent(data.cashback_percent ?? 0)).catch(() => {})
    check([id])
  }, [id, check])

  // Выход назад по клавише Esc.
  useEffect(() => {
    function onKey(e) {
      if (e.key === 'Escape') goBack()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function handleFav(e) {
    e.stopPropagation()
    if (!account) { navigate(`/auth/login?returnTo=/events/${id}`); return }
    toggle(id)
  }

  /** Один тариф — сразу оплата; несколько — сначала выбор тарифа. */
  function startPurchase() {
    if (!account) { navigate(`/auth/login?returnTo=/events/${id}`); return }
    if (multiTier) setPickerOpen(true)
    else if (singleTier) setPayTier(singleTier)
  }

  if (loading) return <EventDetailSkeleton />
  if (error) return <div style={{ padding: 40, color: 'var(--danger)' }}>Ошибка: {error}</div>
  if (!event) return null

  // Сортировка по цене: дешевле — первым (в модалке выбора тоже)
  const tiers = [...(event.tiers ?? [])].sort((a, b) => Number(a.price) - Number(b.price))
  const multiTier = tiers.length > 1
  const singleTier = multiTier ? null : (tiers[0] ?? null)
  const anyAvailable = tiers.some(isTierAvailable)
  const past = isPastEvent(event)
  // Бесплатное событие — все тарифы по 0 ₽: покупка становится регистрацией
  const isFree = tiers.length > 0 && tiers.every(t => Number(t.price) === 0)

  // При нескольких тарифах — сначала выбор; при одном — сразу покупка/регистрация
  const buyLabel = !tiers.length ? 'Билеты недоступны'
    : !anyAvailable
      ? (tiers.every(t => !t.is_open) ? 'Продажи закрыты' : 'Мест нет')
      : multiTier ? 'Выберите тариф' : isFree ? 'Зарегистрироваться' : 'Купить билет'

  return (
    <>
      <Header title={headerTitle} className="app-header" onBack={goBack} backLabel="Назад" />

      <PhotoCarousel
        urls={event.poster_urls ?? []}
        eventId={event.id}
        title={event.title}
        isFav={favoriteIds.has(id)}
        onFav={isPastEvent(event) ? null : handleFav}
      />

      <div style={pageStyle}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16, marginTop: 24 }}>
          <h1 style={{ fontSize: 28, fontWeight: 800, color: 'var(--text-h)', lineHeight: 1.2, textAlign: 'center', wordBreak: 'break-word' }}>
            {event.title}
          </h1>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 6, alignItems: 'center' }}>
            <div style={metaStyle}><RiCalendarLine /> {formatDateTime(event.starts_at)}</div>
            <div className={styles.addrMeta}>
              {[event.city, event.venue_address].filter(Boolean).map((part, i, arr) => (
                <span key={i} className={styles.addrPart}>
                  {i === 0 && <RiMapPinLine />}
                  {part}{i < arr.length - 1 ? ',' : ''}
                </span>
              ))}
            </div>
          </div>

          {((event.categories?.length > 0) || event.age_restriction || cashbackPercent > 0 || organizer) && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, justifyContent: 'center' }}>
              {(event.categories || []).map(cat => <span key={cat} style={badgeStyle}>{cat}</span>)}
              {event.age_restriction && <span style={badgeStyle}>{event.age_restriction}</span>}
              {cashbackPercent > 0 && (
                <span style={{ ...badgeStyle, background: 'rgba(74,222,128,0.12)', color: '#4ade80', borderColor: 'rgba(74,222,128,0.25)' }}>
                  {cashbackPercent}% кэшбэк
                </span>
              )}
              {organizer && (
                <button type="button" onClick={() => {
                  const isOwnOrg = account && account.id === organizer.account_id
                  isOwnOrg ? navigate('/profile') : navigate(`/organizers/${organizer.account_id}`, { state: { from: event.title } })
                }} style={{ ...badgeStyle, cursor: 'pointer', borderColor: 'rgba(124,58,237,0.5)', color: 'var(--accent, #7c3aed)', background: 'rgba(124,58,237,0.1)' }}>
                  {organizer.brand_name}
                </button>
              )}
            </div>
          )}

          <div style={{ background: 'var(--bg-input)', borderRadius: 12, padding: '16px 20px', color: 'var(--text)', lineHeight: 1.65, fontSize: 15, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
            {event.description}
          </div>

          {successMsg && (
            <div style={{ background: 'rgba(74,222,128,0.15)', border: '1px solid rgba(74,222,128,0.3)', borderRadius: 10, padding: '12px 16px', color: '#4ade80', fontWeight: 600, textAlign: 'center' }}>
              {successMsg}
            </div>
          )}

          <div style={{ display: 'flex', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12, padding: '16px 0 0' }}>
            {/* Цена: один тариф — точная, несколько — «от N ₽» */}
            <div>
              <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--accent)' }}>
                {tiers.length ? tierPriceLabel(tiers) : '—'}
              </div>
              {!multiTier && singleTier && singleTier.left / singleTier.total < 0.25 && (
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
                  Осталось: {singleTier.left}
                </div>
              )}
            </div>

            {past ? (
              <div style={{
                padding: '12px 28px', background: 'var(--bg-input)', color: 'var(--text-muted)',
                borderRadius: 40, fontSize: 16, fontWeight: 700, border: '1px solid var(--border)',
                flexShrink: 0, userSelect: 'none', marginLeft: 'auto',
              }}>
                Событие завершено
              </div>
            ) : (
              <button onClick={startPurchase} disabled={!anyAvailable} style={{
                padding: '12px 28px', background: 'var(--accent)', color: '#fff',
                borderRadius: 40, fontSize: 16, fontWeight: 700, border: 'none',
                cursor: anyAvailable ? 'pointer' : 'not-allowed',
                opacity: anyAvailable ? 1 : 0.5,
                flexShrink: 0,
              }}>
                {buyLabel}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Шаг 1 (только при нескольких тарифах) — выбор тарифа */}
      {pickerOpen && (
        <TierPickerModal
          tiers={tiers}
          onPick={(t) => { setPickerOpen(false); setPayTier(t) }}
          onClose={() => setPickerOpen(false)}
        />
      )}

      {/* Шаг 2 — оплата (ShowCash + подтверждение) */}
      {payTier && (
        <PurchaseModal
          eventId={id}
          tier={payTier}
          tierName={multiTier ? payTier.name : undefined}
          onBack={multiTier ? () => { setPayTier(null); setPickerOpen(true) } : undefined}
          onClose={() => setPayTier(null)}
          onSuccess={() => setSuccessMsg(isFree ? 'Вы зарегистрированы!' : 'Билет успешно куплен!')}
        />
      )}
    </>
  )
}
