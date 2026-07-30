/** Форма создания и редактирования события с live-превью. */
import { useState, useEffect, useRef } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  RiDeleteBinLine,
  RiCalendarLine,
  RiMapPinLine,
  RiImageLine,
  RiAddLine,
  RiCloseLine,
  RiLoader4Line,
  RiGroupLine,
  RiCheckboxCircleLine,
  RiTimeLine,
  RiEdit2Line,
  RiQrCodeLine,
  RiFileCopyLine,
  RiExternalLinkLine,
  RiInformationLine,
} from 'react-icons/ri'
import {
  createEvent,
  updateEvent,
  deleteEvent,
  cancelEvent,
  getEvent,
  uploadEventPhoto,
  getCashbackPercent,
  getCommissionPercent,
} from '../../../../entities/event/api/user'
import { getEventTickets, getScannerLinks, createScannerLink, deactivateScannerLink } from '../../../../entities/ticket/api/admin'
import { getMyOrganizer } from '../../../../entities/organizer/api/user'
import { DatePickerInput } from '../../../../shared/ui/DatePickerInput'
import { CATEGORIES, AGE_RESTRICTIONS } from '../../../../shared/config'
import { CityAutocomplete } from '../../../../shared/ui/CityAutocomplete'
import { posterGradient } from '../../../../shared/lib/posterGradient'
import { isPastEvent } from '../../../../shared/lib/dateUtils'
import { PhotoCarousel, tierPriceLabel } from '../../../../entities/event'
import styles from './EventEditorForm.module.css'

const MAX_PHOTOS = 5

/** Макс. длина описания тарифа — столько влезает в карточку тарифа (≈5 строк по ~28 симв.). */
const MAX_TIER_DESC = 140

/** Пустой новый тариф (для формы: цена/кол-во — строки). */
const emptyTier = () => ({ name: '', description: '', price: '', total: '' })

const EMPTY_FORM = {
  title: '',
  description: '',
  categories: [],
  city: '',
  venue_address: '',
  starts_at: '',
  // Базовый тариф «Стандарт» = обычная цена (в упрощённом режиме показываем как одно поле цены)
  tiers: [{ name: 'Стандарт', description: '', price: '', total: '' }],
  poster_urls: [],
  age_restriction: '',
}

function formatDate(dateStr, timeStr) {
  if (!dateStr) return ''
  try {
    return new Date(`${dateStr}T${timeStr || '00:00'}:00`).toLocaleDateString('ru-RU', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return ''
  }
}

// Двусторонняя привязка цены: покупатель ↔ «вы получите» (за вычетом комиссии).
// Цена покупателя — ведущая; net округляем до сотых (копеек), обратный расчёт тоже.
const priceFactor = (commission) => (100 - commission) / 100
const round2 = (n) => Math.round(n * 100) / 100
function netFromBuyer(price, commission) {
  if (price === '' || price == null) return ''
  const f = priceFactor(commission)
  if (f <= 0) return ''
  return String(round2(Number(price) * f))
}
function buyerFromNet(net, commission) {
  if (net === '') return ''
  const f = priceFactor(commission)
  if (f <= 0) return net
  return String(round2(Number(net) / f))
}

/** Модал подтверждения удаления / отмены события. */
function DeleteConfirmModal({ onConfirm, onCancel, loading, isPublished }) {
  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 9999,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'rgba(0,0,0,0.6)',
        backdropFilter: 'blur(4px)',
      }}
    >
      <div
        style={{
          background: 'var(--bg-card, var(--bg))',
          border: '1px solid var(--border)',
          borderRadius: 14,
          padding: '28px 24px',
          maxWidth: 380,
          width: '90%',
          display: 'flex',
          flexDirection: 'column',
          gap: 16,
        }}
      >
        <div style={{ fontSize: 18, fontWeight: 700 }}>
          {isPublished ? 'Отменить событие?' : 'Удалить событие?'}
        </div>
        <div style={{ fontSize: 14, color: 'var(--text-muted)', lineHeight: 1.5 }}>
          {isPublished
            ? 'Событие будет отменено. Все покупатели получат возврат средств на кошелёк.'
            : 'Событие будет удалено безвозвратно.'}
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button
            onClick={onCancel}
            disabled={loading}
            style={{
              flex: 1,
              padding: 10,
              borderRadius: 10,
              border: '1px solid var(--border)',
              background: 'none',
              color: 'var(--text)',
              fontWeight: 600,
              fontSize: 14,
              cursor: 'pointer',
            }}
          >
            Отмена
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            style={{
              flex: 1,
              padding: 10,
              borderRadius: 10,
              border: 'none',
              background: 'var(--danger, #f4212e)',
              color: '#fff',
              fontWeight: 600,
              fontSize: 14,
              cursor: loading ? 'not-allowed' : 'pointer',
              opacity: loading ? 0.7 : 1,
            }}
          >
            {loading
              ? isPublished ? 'Отменяем…' : 'Удаляем…'
              : isPublished ? 'Отменить событие' : 'Удалить'}
          </button>
        </div>
      </div>
    </div>
  )
}

/** Загрузчик фотографий события — сетка слотов. */
function PhotoUploader({ urls, onChange }) {
  const fileInputRef = useRef(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState(null)

  async function handleFileChange(e) {
    const file = e.target.files?.[0]
    if (!file) return
    e.target.value = ''
    setUploading(true)
    setUploadError(null)
    try {
      const { url } = await uploadEventPhoto(file)
      onChange([...urls, url])
    } catch (err) {
      setUploadError(err.message || 'Ошибка загрузки')
    } finally {
      setUploading(false)
    }
  }

  function removePhoto(idx) {
    onChange(urls.filter((_, i) => i !== idx))
  }

  function moveFirst(idx) {
    if (idx === 0) return
    const next = [...urls]
    next.unshift(next.splice(idx, 1)[0])
    onChange(next)
  }

  const canAdd = urls.length < MAX_PHOTOS && !uploading

  return (
    <div>
      <div className={styles.uploaderGrid}>
        {urls.map((url, idx) => (
          <div
            key={url}
            className={`${styles.uploaderSlot} ${styles.uploaderSlotFilled}${idx === 0 ? ` ${styles.uploaderSlotMain}` : ''}`}
            onClick={() => moveFirst(idx)}
            title={idx === 0 ? 'Главное фото' : 'Нажмите, чтобы сделать главным'}
          >
            <img src={url} alt={`фото ${idx + 1}`} />
            {idx === 0 && <div className={styles.uploaderMainBadge}>Главное</div>}
            <button
              type="button"
              className={styles.uploaderRemove}
              onClick={(e) => {
                e.stopPropagation()
                removePhoto(idx)
              }}
              title="Удалить"
            >
              <RiCloseLine />
            </button>
          </div>
        ))}

        {canAdd && (
          <div
            className={`${styles.uploaderSlot} ${styles.uploaderSlotAdd}`}
            onClick={() => fileInputRef.current?.click()}
          >
            {uploading ? (
              <RiLoader4Line className={styles.uploaderSpinner} />
            ) : (
              <RiAddLine />
            )}
            <span>
              {uploading ? 'Загрузка…' : urls.length === 0 ? 'Добавить фото' : 'Ещё фото'}
            </span>
          </div>
        )}
      </div>

      {uploadError && (
        <div style={{ marginTop: 6, fontSize: 12, color: 'var(--danger)' }}>
          {uploadError}
        </div>
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp,image/gif"
        style={{ display: 'none' }}
        onChange={handleFileChange}
      />
    </div>
  )
}

/** Live-превью события — отображает событие глазами пользователя. */
function EventPreview({ form, startsAtTime, cashbackPercent, brandName, isPast, showTiers = true }) {
  const hasTitle = form.title.trim()

  // Тарифы как на реальной странице: нормализуем, сортируем по цене (дешевле — первым).
  // В упрощённом режиме (создание без тарифов) показываем только базовый «Стандарт».
  const previewTiers = (showTiers ? (form.tiers ?? []) : (form.tiers ?? []).slice(0, 1))
    .filter((t) => t.name.trim() || t.price !== '')
    .map((t, idx) => ({
      id: t.id ?? `p${idx}`,
      name: t.name.trim() || 'Тариф',
      description: t.description ?? '',
      price: t.price === '' ? 0 : Number(t.price),
      total: t.total === '' ? 0 : Number(t.total),
      left: t.left ?? (t.total === '' ? 0 : Number(t.total)),
      is_open: t.is_open ?? true,
    }))
    .sort((a, b) => a.price - b.price)
  const multiTier = previewTiers.length > 1
  // Один тариф — точная цена, несколько — «от N ₽» (как на странице события)
  const priceLabel = previewTiers.length === 0 ? null : tierPriceLabel(previewTiers)

  const metaStyle = {
    display: 'flex',
    alignItems: 'center',
    gap: 6,
    color: 'var(--text-muted)',
    fontSize: 13,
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

  return (
    <div className={styles.preview}>
      {form.poster_urls.length > 0 ? (
        <PhotoCarousel urls={form.poster_urls} title={form.title} />
      ) : (
        <div style={{ position: 'relative', width: '100%', aspectRatio: '16/9' }}>
          <div
            style={{
              position: 'absolute',
              left: '10%',
              top: '50%',
              width: '80%',
              aspectRatio: '16/9',
              transform: 'translateY(-50%)',
              borderRadius: 12,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8,
              background: hasTitle ? posterGradient(form.title) : 'var(--bg-secondary)',
              border: '2px dashed var(--border)',
              color: 'var(--text-muted)',
              fontSize: 13,
            }}
          >
            <RiImageLine style={{ fontSize: 28, opacity: 0.4 }} />
            <span style={{ opacity: 0.5 }}>Постер события</span>
          </div>
        </div>
      )}

      <div style={{ padding: '14px 16px 0', display: 'flex', flexDirection: 'column', gap: 12 }}>
        <h2
          style={{
            fontSize: 20,
            fontWeight: 800,
            color: 'var(--text-h)',
            lineHeight: 1.25,
            margin: 0,
            textAlign: 'center',
            wordBreak: 'break-word',
          }}
        >
          {hasTitle ? (
            form.title
          ) : (
            <span style={{ opacity: 0.35, fontStyle: 'italic' }}>Название события</span>
          )}
        </h2>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 4, alignItems: 'center' }}>
          <span style={metaStyle}>
            <RiCalendarLine />
            {form.starts_at ? (
              formatDate(form.starts_at, startsAtTime)
            ) : (
              <span style={{ opacity: 0.35, fontStyle: 'italic' }}>Дата и время</span>
            )}
          </span>
          {form.city || form.venue_address ? (
            <div className={styles.addrMeta}>
              {[form.city, form.venue_address].filter(Boolean).map((part, i, arr) => (
                <span key={i} className={styles.addrPart}>
                  {i === 0 && <RiMapPinLine />}
                  {part}
                  {i < arr.length - 1 ? ',' : ''}
                </span>
              ))}
            </div>
          ) : (
            <span style={metaStyle}>
              <RiMapPinLine />
              <span style={{ opacity: 0.35, fontStyle: 'italic' }}>Город, адрес</span>
            </span>
          )}
        </div>

        {(form.categories.length > 0 || form.age_restriction || cashbackPercent > 0 || brandName) && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, justifyContent: 'center' }}>
            {form.categories.map((c) => (
              <span key={c} style={badgeStyle}>{c}</span>
            ))}
            {form.age_restriction && (
              <span style={badgeStyle}>{form.age_restriction}</span>
            )}
            {cashbackPercent > 0 && (
              <span style={{ ...badgeStyle, background: 'rgba(74,222,128,0.12)', color: '#4ade80', borderColor: 'rgba(74,222,128,0.25)' }}>
                {cashbackPercent}% кэшбэк
              </span>
            )}
            {brandName && (
              <span style={{ ...badgeStyle, borderColor: 'rgba(124,58,237,0.5)', color: 'var(--accent, #7c3aed)', background: 'rgba(124,58,237,0.1)' }}>
                {brandName}
              </span>
            )}
          </div>
        )}

        <div
          style={{
            background: 'var(--bg-input)',
            borderRadius: 10,
            padding: '12px 14px',
            color: form.description.trim() ? 'var(--text)' : 'var(--text-muted)',
            lineHeight: 1.6,
            fontSize: 13,
            whiteSpace: 'pre-wrap',
            fontStyle: form.description.trim() ? 'normal' : 'italic',
            opacity: form.description.trim() ? 1 : 0.5,
            minHeight: 52,
          }}
        >
          {form.description.trim() || 'Описание события появится здесь…'}
        </div>

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            paddingBottom: 16,
            marginTop: 2,
          }}
        >
          {/* Цена: один тариф — точная, несколько — «от N ₽» */}
          <div style={{ fontSize: 18, fontWeight: 800, color: 'var(--accent)' }}>
            {priceLabel === null ? (
              <span style={{ opacity: 0.35, fontStyle: 'italic', fontSize: 14 }}>Цена</span>
            ) : (
              priceLabel
            )}
          </div>
          {isPast ? (
            <div style={{
              padding: '8px 18px',
              background: 'var(--bg-input)',
              color: 'var(--text-muted)',
              border: '1px solid var(--border)',
              borderRadius: 20,
              fontSize: 13,
              fontWeight: 700,
              userSelect: 'none',
              marginLeft: 'auto',
            }}>
              Событие завершено
            </div>
          ) : (
            <button style={{
              padding: '8px 18px',
              background: 'var(--accent)',
              color: '#fff',
              border: 'none',
              borderRadius: 20,
              fontSize: 13,
              fontWeight: 700,
              opacity: 0.45,
              cursor: 'not-allowed',
            }} disabled>
              {multiTier ? 'Выберите тариф' : 'Купить билет'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

/** Список посетителей события. */
function AttendeesTab({ eventId }) {
  const [tickets, setTickets] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    getEventTickets(eventId)
      .then((data) => setTickets(Array.isArray(data) ? data : []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [eventId])

  if (loading) {
    return (
      <div style={{ padding: '32px 0', color: 'var(--text-muted)', textAlign: 'center' }}>
        Загружаем список…
      </div>
    )
  }
  if (error) {
    return <div style={{ padding: '24px 0', color: 'var(--danger)' }}>{error}</div>
  }
  if (tickets.length === 0) {
    return (
      <div
        style={{
          padding: '48px 0',
          textAlign: 'center',
          color: 'var(--text-muted)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 10,
        }}
      >
        <RiGroupLine style={{ fontSize: 36, opacity: 0.3 }} />
        Билеты ещё не куплены
      </div>
    )
  }

  return (
    <div className={styles.attendeesList}>
      <div className={styles.attendeesHeader}>
        <span className={styles.attendeesColHead}>Имя</span>
        <span className={styles.attendeesColHead}>Email</span>
        <span className={styles.attendeesColHead}>Username</span>
        <span className={styles.attendeesColHead}>Цена</span>
        <span className={styles.attendeesColHead}>Статус</span>
        <span className={styles.attendeesColHead}>Просканировал</span>
        <span className={styles.attendeesColHead}>Дата</span>
      </div>
      {tickets.map((t) => (
        <div className={styles.attendeesRow} key={t.id}>
          <div className={styles.attendeesRowScroll}>
            <div className={styles.attendeesRowContent}>
              <span
                data-label="Имя"
                className={`${styles.attendeesCell} ${styles.attendeesCellName}`}
              >
                {[t.buyer_first_name, t.buyer_last_name].filter(Boolean).join(' ') || '—'}
              </span>
              <span
                data-label="Email"
                className={`${styles.attendeesCell} ${styles.attendeesCellEmail} ${styles.attendeesCellMuted}`}
              >
                {t.buyer_email || '—'}
              </span>
              <span
                data-label="Username"
                className={`${styles.attendeesCell} ${styles.attendeesCellUsername} ${styles.attendeesCellMuted}`}
              >
                {t.buyer_username ? `@${t.buyer_username}` : '—'}
              </span>
              <span
                data-label="Цена"
                className={`${styles.attendeesCell} ${styles.attendeesCellPrice}`}
              >
                {Number(t.price_paid) === 0 ? 'Бесплатно' : `${Number(t.price_paid).toLocaleString('ru-RU')} ₽`}
              </span>
              <span
                data-label="Статус"
                className={`${styles.attendeesCell} ${styles.attendeesCellStatus}`}
              >
                {t.is_used ? (
                  <span className={`${styles.attendeesBadge} ${styles.attendeesBadgeUsed}`}>
                    <RiCheckboxCircleLine /> Использован
                  </span>
                ) : (
                  <span className={`${styles.attendeesBadge} ${styles.attendeesBadgePending}`}>
                    <RiTimeLine /> Не использован
                  </span>
                )}
              </span>
              <span
                data-label="Просканировал"
                className={`${styles.attendeesCell} ${styles.attendeesCellScanner} ${styles.attendeesCellMuted}`}
              >
                {t.scanned_by || '—'}
              </span>
              <span
                data-label="Дата"
                className={`${styles.attendeesCell} ${styles.attendeesCellDate} ${styles.attendeesCellMuted}`}
              >
                {new Date(t.created_at).toLocaleDateString('ru-RU', {
                  day: '2-digit',
                  month: '2-digit',
                  year: 'numeric',
                })}
              </span>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

function useLiveCountdown(expiresAt) {
  const [remaining, setRemaining] = useState(() => {
    if (!expiresAt) return null
    return Math.max(0, Math.floor((new Date(expiresAt) - Date.now()) / 1000))
  })

  useEffect(() => {
    if (!expiresAt) return
    const tick = () => {
      const secs = Math.max(0, Math.floor((new Date(expiresAt) - Date.now()) / 1000))
      setRemaining(secs)
    }
    tick()
    const id = setInterval(tick, 1000)
    return () => clearInterval(id)
  }, [expiresAt])

  return remaining
}

function formatCountdown(secs) {
  if (secs == null) return null
  const h = Math.floor(secs / 3600)
  const m = Math.floor((secs % 3600) / 60)
  const s = secs % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function linkStatusKey(link) {
  if (!link.activated_at) return 'inactive'
  if (link.is_active) return 'active'
  return 'expired'
}

function ScannerLinkCard({ link, deactivating, copied, onCopy, onOpen, onDeactivate }) {
  const status = linkStatusKey(link)
  const remaining = useLiveCountdown(status === 'active' ? link.expires_at : null)
  const isExpiring = remaining != null && remaining < 600

  const tintClass = {
    active:   styles.scannerCardActive,
    expired:  styles.scannerCardExpired,
    inactive: styles.scannerCardInactive,
  }[status]

  const dotClass = {
    active:   styles.scannerDotActive,
    expired:  styles.scannerDotExpired,
    inactive: styles.scannerDotInactive,
  }[status]

  const statusLabel = {
    active:   'Активна',
    expired:  'Истекла',
    inactive: 'Не активирована',
  }[status]

  const statusColor = {
    active:   '#4ade80',
    expired:  '#fca5a5',
    inactive: 'var(--text-muted)',
  }[status]

  return (
    <div className={`${styles.scannerCard} ${tintClass}`}>
      <div className={styles.scannerCardBody}>
        <div className={`${styles.scannerCardName} ${!link.name ? styles.scannerCardNameEmpty : ''}`}>
          {link.name || 'Без имени'}
        </div>
        <button
          className={`${styles.scannerCopyHint} ${copied === link.token ? styles.scannerCopyHintDone : ''}`}
          onClick={() => onCopy(link.token)}
        >
          {copied === link.token
            ? <><RiCheckboxCircleLine style={{ fontSize: 13 }} /> Скопировано!</>
            : <><RiFileCopyLine style={{ fontSize: 13 }} /> Скопировать ссылку</>
          }
        </button>
        <div className={styles.scannerCardMeta}>
          <div className={styles.scannerStatusRow}>
            <span className={`${styles.scannerDot} ${dotClass}`} />
            <span className={styles.scannerStatusLabel} style={{ color: statusColor }}>
              {statusLabel}
            </span>
          </div>
          {status === 'active' && remaining != null && (
            <span className={`${styles.scannerTimer} ${isExpiring ? styles.scannerTimerExpiring : ''}`}>
              {formatCountdown(remaining)}
            </span>
          )}
        </div>
      </div>
      <div className={styles.scannerCardActions}>
        <button
          className={styles.scannerActionBtn}
          onClick={() => onOpen(link.token)}
          title="Открыть ссылку"
        >
          <RiExternalLinkLine style={{ fontSize: 16 }} />
        </button>
        {link.is_active && (
          <button
            className={`${styles.scannerActionBtn} ${styles.scannerActionBtnDanger}`}
            onClick={() => onDeactivate(link.id)}
            disabled={deactivating === link.id}
            title="Деактивировать"
          >
            <RiCloseLine style={{ fontSize: 16 }} />
          </button>
        )}
      </div>
    </div>
  )
}

/** Вкладка управления делегатскими ссылками сканера. */
function ScannerLinksTab({ eventId }) {
  const [links, setLinks] = useState([])
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [deactivating, setDeactivating] = useState(null)
  const [error, setError] = useState(null)
  const [copied, setCopied] = useState(null)
  const [newName, setNewName] = useState('')
  const [formOpen, setFormOpen] = useState(false)

  useEffect(() => {
    getScannerLinks(eventId)
      .then((data) => setLinks(Array.isArray(data) ? data : []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [eventId])

  async function handleCreate() {
    setCreating(true)
    setError(null)
    try {
      const link = await createScannerLink(eventId, newName.trim() || null)
      setLinks((prev) => [link, ...prev])
      setNewName('')
      setFormOpen(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setCreating(false)
    }
  }

  async function handleDeactivate(linkId) {
    setDeactivating(linkId)
    setError(null)
    try {
      const updated = await deactivateScannerLink(eventId, linkId)
      setLinks((prev) => prev.map((l) => (l.id === linkId ? updated : l)))
    } catch (err) {
      setError(err.message)
    } finally {
      setDeactivating(null)
    }
  }

  function copyLink(token) {
    const url = `${window.location.origin}/scan/${token}`
    navigator.clipboard.writeText(url).then(() => {
      setCopied(token)
      setTimeout(() => setCopied(null), 2000)
    })
  }

  function openLink(token) {
    window.open(`${window.location.origin}/scan/${token}`, '_blank')
  }

  return (
    <div className={styles.scannerWrap}>
      {formOpen ? (
        <div className={styles.scannerAddForm}>
          <div className={styles.scannerAddFormRow}>
            <input
              className={styles.scannerAddInput}
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Имя исполнителя"
              disabled={creating}
              autoFocus
              onKeyDown={(e) => e.key === 'Enter' && !creating && handleCreate()}
            />
            <button className={styles.scannerAddBtn} onClick={handleCreate} disabled={creating}>
              <RiAddLine />
              {creating ? 'Создаём…' : 'Создать'}
            </button>
          </div>
          <button className={styles.scannerAddCancel} onClick={() => { setFormOpen(false); setNewName('') }}>
            Отмена
          </button>
        </div>
      ) : (
        <button className={styles.scannerAddSlot} onClick={() => setFormOpen(true)}>
          <RiAddLine style={{ fontSize: 18 }} />
          Новая ссылка
        </button>
      )}

      {error && <div className={styles.scannerError}>{error}</div>}

      {loading ? (
        <div style={{ padding: '32px 0', color: 'var(--text-muted)', textAlign: 'center' }}>Загружаем…</div>
      ) : links.length === 0 ? (
        <div className={styles.scannerEmpty}>
          <RiQrCodeLine className={styles.scannerEmptyIcon} />
          Ссылок пока нет
        </div>
      ) : (
        links.map((link) => (
          <ScannerLinkCard
            key={link.id}
            link={link}
            deactivating={deactivating}
            copied={copied}
            onCopy={copyLink}
            onOpen={openLink}
            onDeactivate={handleDeactivate}
          />
        ))
      )}
    </div>
  )
}

/** Форма создания и редактирования события с live-превью. */
export function EventEditorForm() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const navigate = useNavigate()

  const [tab, setTab] = useState('editor')
  const [form, setForm] = useState(EMPTY_FORM)
  const [startsAtTime, setStartsAtTime] = useState('12:00')
  const [original, setOriginal] = useState(null)
  const [originalTime, setOriginalTime] = useState('12:00')
  const [eventStatus, setEventStatus] = useState(null)
  const [eventStartsAt, setEventStartsAt] = useState(null)
  const [loading, setLoading] = useState(isEdit)
  const [submitting, setSubmitting] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [showDeleteModal, setShowDeleteModal] = useState(false)
  const [error, setError] = useState(null)
  const [cashbackPercent, setCashbackPercent] = useState(0)
  const [commissionPercent, setCommissionPercent] = useState(0)
  const [brandName, setBrandName] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})
  // Расширенные тарифы. В редактировании всегда включены (у события уже есть тарифы),
  // при создании — по кнопке «Добавить тарифы».
  const [tieredMode, setTieredMode] = useState(false)
  const showTierEditor = isEdit || tieredMode

  const isRejected = eventStatus?.moderation_status === 'rejected'
  const isPublished = eventStatus?.status === 'published'
  const isPast = isEdit && isPastEvent({ starts_at: eventStartsAt })

  useEffect(() => {
    getCashbackPercent()
      .then((data) => setCashbackPercent(data.cashback_percent ?? 0))
      .catch(() => {})
    getCommissionPercent()
      .then((data) => setCommissionPercent(data.commission_percent ?? 0))
      .catch(() => {})
    getMyOrganizer()
      .then((org) => setBrandName(org.brand_name ?? null))
      .catch(() => {})
  }, [])

  useEffect(() => {
    if (!isEdit) return
    getEvent(id)
      .then((event) => {
        const filled = {
          title: event.title ?? '',
          description: event.description ?? '',
          categories: event.categories ?? [],
          city: event.city ?? '',
          venue_address: event.venue_address ?? '',
          starts_at: event.starts_at ? event.starts_at.slice(0, 10) : '',
          tiers: (event.tiers ?? []).map((t) => ({
            id: t.id,
            name: t.name,
            description: t.description ?? '',
            price: String(t.price),
            total: String(t.total),
            left: t.left,
            is_open: t.is_open,
          })),
          poster_urls: event.poster_urls ?? [],
          age_restriction: event.age_restriction ?? '',
        }
        const time = event.starts_at ? event.starts_at.slice(11, 16) : '12:00'
        setForm(filled)
        setStartsAtTime(time)
        setOriginal(filled)
        setOriginalTime(time)
        setEventStatus({ status: event.status, moderation_status: event.moderation_status })
        setEventStartsAt(event.starts_at ?? null)
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [id, isEdit])

  function handleChange(e) {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  function toggleCategory(cat) {
    setForm((prev) => ({
      ...prev,
      categories: prev.categories.includes(cat)
        ? prev.categories.filter((c) => c !== cat)
        : [...prev.categories, cat],
    }))
  }

  function updateTier(idx, patch) {
    setForm((prev) => ({
      ...prev,
      tiers: prev.tiers.map((t, i) => (i === idx ? { ...t, ...patch } : t)),
    }))
  }

  function addTier() {
    setForm((prev) => ({ ...prev, tiers: [...prev.tiers, emptyTier()] }))
  }

  // Включить расширенные тарифы (обычная цена становится тарифом «Стандарт»)
  function enableTiers() {
    setTieredMode(true)
    setForm((prev) => ({
      ...prev,
      tiers: prev.tiers.map((t, i) => (i === 0 && !t.name.trim() ? { ...t, name: 'Стандарт' } : t)),
    }))
  }

  function removeTier(idx) {
    // Удалять можно только новые (без id); существующие — только закрытие продаж.
    setForm((prev) => ({ ...prev, tiers: prev.tiers.filter((t, i) => i !== idx) }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const errors = {}
    if (!form.title.trim()) errors.title = 'Введите название'
    if (!form.description.trim()) errors.description = 'Введите описание'
    if (form.poster_urls.length === 0) errors.poster_urls = 'Добавьте минимум одно фото'
    if (form.categories.length === 0) errors.categories = 'Выберите хотя бы одну категорию'
    if (!form.starts_at) errors.starts_at = 'Выберите дату и время'
    if (!form.city.trim()) errors.city = 'Введите город'
    if (!form.venue_address.trim()) errors.venue_address = 'Введите адрес площадки'
    // В упрощённом режиме (создание без тарифов) учитываем только «Стандарт»
    const activeTiers = showTierEditor ? form.tiers : form.tiers.slice(0, 1)
    if (activeTiers.length === 0) {
      errors.tiers = 'Добавьте хотя бы один тариф'
    } else if (activeTiers.some((t) => (t.description || '').length > MAX_TIER_DESC)) {
      errors.tiers = `Описание тарифа не должно превышать ${MAX_TIER_DESC} символов`
    } else if (activeTiers.some((t) => !t.name.trim() || t.price === '' || t.total === '' || Number(t.total) < 1)) {
      errors.tiers = showTierEditor
        ? 'Заполните название, цену и количество во всех тарифах'
        : 'Укажите цену и количество билетов'
    }
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors)
      return
    }
    setFieldErrors({})
    setSubmitting(true)
    setError(null)
    try {
      function buildISO(date, time) {
        return new Date(`${date}T${time || '00:00'}:00`).toISOString()
      }

      const buildTierAdd = (t) => ({
        name: t.name.trim(),
        description: t.description ?? '',
        price: Number(t.price),
        total: Number(t.total),
      })

      if (isEdit) {
        const diff = {}
        for (const key of Object.keys(form)) {
          if (key === 'tiers') continue // тарифы обрабатываются отдельно
          if (key === 'categories' || key === 'poster_urls') {
            const orig = JSON.stringify(original[key] ?? [])
            const curr = JSON.stringify(form[key])
            if (curr !== orig) diff[key] = form[key]
          } else if (form[key] !== original[key]) {
            diff[key] = form[key] || null
          }
        }
        if (form.starts_at !== original.starts_at || startsAtTime !== originalTime) {
          diff.starts_at = buildISO(form.starts_at || original.starts_at, startsAtTime)
        }

        // Новые тарифы → tiers_to_add; изменение цены / закрытие существующих → tiers_to_update
        const tiersToAdd = form.tiers.filter((t) => !t.id).map(buildTierAdd)
        const tiersToUpdate = []
        for (const t of form.tiers.filter((t) => t.id)) {
          const orig = (original.tiers ?? []).find((o) => o.id === t.id)
          if (!orig) continue
          const patch = { tier_id: t.id }
          let changed = false
          if (Number(t.price) !== Number(orig.price)) { patch.price = Number(t.price); changed = true }
          if (t.is_open !== orig.is_open) { patch.is_open = t.is_open; changed = true }
          if (t.name.trim() !== String(orig.name).trim()) { patch.name = t.name.trim(); changed = true }
          if ((t.description ?? '') !== (orig.description ?? '')) { patch.description = t.description ?? ''; changed = true }
          if (Number(t.total) !== Number(orig.total)) { patch.total = Number(t.total); changed = true }
          if (changed) tiersToUpdate.push(patch)
        }
        if (tiersToAdd.length) diff.tiers_to_add = tiersToAdd
        if (tiersToUpdate.length) diff.tiers_to_update = tiersToUpdate

        if (Object.keys(diff).length > 0) await updateEvent(id, diff)
      } else {
        await createEvent({
          title: form.title,
          description: form.description,
          categories: form.categories,
          city: form.city,
          venue_address: form.venue_address,
          starts_at: buildISO(form.starts_at, startsAtTime),
          tiers: (tieredMode ? form.tiers : form.tiers.slice(0, 1)).map(buildTierAdd),
          poster_urls: form.poster_urls,
          age_restriction: form.age_restriction || null,
        })
      }
      navigate('/profile')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleDelete() {
    setDeleting(true)
    try {
      if (isPublished) {
        await cancelEvent(id)
      } else {
        await deleteEvent(id)
      }
      navigate('/profile')
    } catch (err) {
      setError(err.message)
      setDeleting(false)
      setShowDeleteModal(false)
    }
  }

  if (loading) {
    return (
      <div className={styles.editor}>
        <div style={{ padding: '40px 16px', color: 'var(--text-muted)' }}>Загрузка…</div>
      </div>
    )
  }

  return (
    <div className={styles.editor}>
      {isEdit && (
        <div className={styles.editorTabs}>
          <button
            className={`${styles.editorTab}${tab === 'editor' ? ` ${styles.editorTabActive}` : ''}`}
            onClick={() => setTab('editor')}
            type="button"
          >
            <RiEdit2Line />
            Редактор
          </button>
          <button
            className={`${styles.editorTab}${tab === 'attendees' ? ` ${styles.editorTabActive}` : ''}`}
            onClick={() => setTab('attendees')}
            type="button"
          >
            <RiGroupLine />
            Список посетителей
          </button>
          <button
            className={`${styles.editorTab}${tab === 'scanner' ? ` ${styles.editorTabActive}` : ''}`}
            onClick={() => setTab('scanner')}
            type="button"
          >
            <RiQrCodeLine />
            Ссылки сканера
          </button>
        </div>
      )}

      {isEdit && tab === 'attendees' ? (
        <div className={styles.attendeesWrap}>
          <AttendeesTab eventId={id} />
        </div>
      ) : isEdit && tab === 'scanner' ? (
        <ScannerLinksTab eventId={id} />
      ) : (
        <div className={styles.layout}>
          {/* Форма */}
          <form className={styles.body} onSubmit={handleSubmit} noValidate>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span className={styles.title}>
                {isEdit ? 'Редактировать событие' : 'Новое событие'}
              </span>
              {isEdit && (
                <button
                  type="button"
                  className={styles.deleteBtn}
                  onClick={() => setShowDeleteModal(true)}
                >
                  <RiDeleteBinLine />
                  <span>Удалить</span>
                </button>
              )}
            </div>

            {error && <div className={styles.error}>{error}</div>}

            {isRejected && (
              <div className={`${styles.notice} ${styles.noticeRejected}`}>
                Событие было отклонено администратором. После сохранения оно уйдёт на повторную проверку.
              </div>
            )}
            {isPublished && (
              <div className={`${styles.notice} ${styles.noticePublished}`}>
                Изменения опубликованного события сначала пройдут проверку. До одобрения в ленте останется текущая версия.
              </div>
            )}
            {isPast && (
              <div className={`${styles.notice} ${styles.noticePast}`}>
                Событие уже завершилось — редактирование недоступно.
              </div>
            )}

            <div className={styles.field}>
              <label className={styles.label}>Название *</label>
              <input
                name="title"
                value={form.title}
                onChange={handleChange}
                placeholder="Например: Джазовый вечер"
              />
              {fieldErrors.title && (
                <div className={styles.fieldError}>{fieldErrors.title}</div>
              )}
            </div>

            <div className={styles.field}>
              <label className={styles.label}>Описание *</label>
              <textarea
                name="description"
                value={form.description}
                onChange={handleChange}
                placeholder="Расскажите о событии"
              />
              {fieldErrors.description && (
                <div className={styles.fieldError}>{fieldErrors.description}</div>
              )}
            </div>

            <div className={styles.field}>
              <label className={styles.label}>
                Фотографии (до {MAX_PHOTOS} шт., первая — главная) *
              </label>
              <PhotoUploader
                urls={form.poster_urls}
                onChange={(urls) => setForm((prev) => ({ ...prev, poster_urls: urls }))}
              />
              {fieldErrors.poster_urls && (
                <div className={styles.fieldError}>{fieldErrors.poster_urls}</div>
              )}
            </div>

            <div className={styles.field}>
              <label className={styles.label}>Категории *</label>
              <div className={styles.chips}>
                {CATEGORIES.map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    className={`${styles.chip}${form.categories.includes(cat) ? ` ${styles.chipActive}` : ''}`}
                    onClick={() => toggleCategory(cat)}
                  >
                    {cat}
                  </button>
                ))}
              </div>
              {fieldErrors.categories && (
                <div className={styles.fieldError}>{fieldErrors.categories}</div>
              )}
            </div>

            <div className={styles.row}>
              <div className={styles.field}>
                <label className={styles.label}>Возрастное ограничение</label>
                <select
                  name="age_restriction"
                  value={form.age_restriction}
                  onChange={handleChange}
                >
                  <option value="">Не указано</option>
                  {AGE_RESTRICTIONS.map((a) => (
                    <option key={a} value={a}>{a}</option>
                  ))}
                </select>
              </div>
              <div className={styles.field}>
                <label className={styles.label}>Дата и время *</label>
                <DatePickerInput
                  value={form.starts_at}
                  onChange={(date) => setForm((prev) => ({ ...prev, starts_at: date ?? '' }))}
                  placeholder="Выбрать дату и время"
                  withTime
                  timeValue={startsAtTime}
                  onTimeChange={setStartsAtTime}
                />
                {fieldErrors.starts_at && (
                  <div className={styles.fieldError}>{fieldErrors.starts_at}</div>
                )}
              </div>
            </div>

            <div className={styles.row}>
              <div className={styles.field}>
                <label className={styles.label}>Город *</label>
                <CityAutocomplete
                  value={form.city}
                  onChange={(v) => setForm((prev) => ({ ...prev, city: v }))}
                  placeholder="Москва"
                />
                {fieldErrors.city && (
                  <div className={styles.fieldError}>{fieldErrors.city}</div>
                )}
              </div>
              <div className={styles.field}>
                <label className={styles.label}>Адрес площадки *</label>
                <input
                  name="venue_address"
                  value={form.venue_address}
                  onChange={handleChange}
                  placeholder="ул. Пушкина, д. 1"
                />
                {fieldErrors.venue_address && (
                  <div className={styles.fieldError}>{fieldErrors.venue_address}</div>
                )}
              </div>
            </div>

            {commissionPercent > 0 && (
              <div className={styles.commission}>
                <RiInformationLine className={styles.commissionIcon} />
                <div className={styles.commissionBody}>
                  <b>Комиссия площадки: {commissionPercent}%</b> — удерживается с цены билета.
                  Задайте цену покупателя или сумму «вы получите» — второе поле пересчитается.
                  <div className={styles.commissionNote}>
                    Выплата — после мероприятия, за вычетом возвратов.
                  </div>
                </div>
              </div>
            )}

            {!showTierEditor ? (
              <>
                <div className={styles.row}>
                  <div className={styles.field}>
                    <label className={styles.label}>Покупатель заплатит (₽, 0 = бесплатно) *</label>
                    <input
                      type="number" min="0" step="0.01" placeholder="0"
                      value={form.tiers[0].price}
                      onChange={(e) => updateTier(0, { price: e.target.value })}
                    />
                  </div>
                  {commissionPercent > 0 && (
                    <div className={styles.field}>
                      <label className={styles.label}>Вы получите (₽, −{commissionPercent}%)</label>
                      <input
                        type="number" min="0" step="0.01" placeholder="0"
                        value={netFromBuyer(form.tiers[0].price, commissionPercent)}
                        onChange={(e) => updateTier(0, { price: buyerFromNet(e.target.value, commissionPercent) })}
                      />
                    </div>
                  )}
                </div>
                <div className={styles.row}>
                  <div className={styles.field}>
                    <label className={styles.label}>Количество билетов *</label>
                    <input
                      type="number" min="1" placeholder="100"
                      value={form.tiers[0].total}
                      onChange={(e) => updateTier(0, { total: e.target.value })}
                    />
                  </div>
                </div>
                <button type="button" onClick={enableTiers} className={styles.addTierBtn}>
                  <RiAddLine /> Добавить тарифы для билетов
                </button>
                <div className={styles.addTierHint}>
                  Разные цены для категорий (VIP, стандарт и т.д.). Обычная цена станет тарифом «Стандарт».
                </div>
                {fieldErrors.tiers && (
                  <div className={styles.fieldError}>{fieldErrors.tiers}</div>
                )}
              </>
            ) : (
            <div className={styles.field}>
              <div className={styles.tierEditorHead}>
                <label className={styles.label} style={{ margin: 0 }}>Тарифы (цена в ₽, 0 = бесплатно) *</label>
                {!isEdit && (
                  <button type="button" onClick={() => setTieredMode(false)} className={styles.tierCollapse}>
                    <RiCloseLine /> Свернуть
                  </button>
                )}
              </div>
              <div className={styles.tierList}>
                {form.tiers.map((t, i) => {
                  const existing = Boolean(t.id)
                  const orig = existing ? (original?.tiers ?? []).find((o) => o.id === t.id) : null
                  const sold = orig ? Math.max(0, Number(orig.total) - Number(orig.left)) : 0
                  const descLen = (t.description || '').length
                  const descOver = descLen > MAX_TIER_DESC
                  const closed = existing && t.is_open === false
                  return (
                    <div key={t.id ?? `new-${i}`} className={`${styles.tierCard}${closed ? ' ' + styles.tierCardClosed : ''}`}>
                      <div className={`${styles.tierGrid}${commissionPercent > 0 ? '' : ' ' + styles.tierGridNoNet}`}>
                        <div className={`${styles.tierCell} ${styles.tierName}`}>
                          <span className={styles.tierCellLabel}>Название</span>
                          <input placeholder="Стандарт" value={t.name}
                            onChange={(e) => updateTier(i, { name: e.target.value })} />
                        </div>
                        <div className={styles.tierCell}>
                          <span className={styles.tierCellLabel}>Цена ₽</span>
                          <input type="number" min="0" step="0.01" placeholder="0" value={t.price}
                            onChange={(e) => updateTier(i, { price: e.target.value })} />
                        </div>
                        {commissionPercent > 0 && (
                          <div className={styles.tierCell}>
                            <span className={styles.tierCellLabel} title={`За вычетом комиссии ${commissionPercent}%`}>Вы получите</span>
                            <input type="number" min="0" step="0.01" placeholder="0"
                              value={netFromBuyer(t.price, commissionPercent)}
                              onChange={(e) => updateTier(i, { price: buyerFromNet(e.target.value, commissionPercent) })} />
                          </div>
                        )}
                        <div className={styles.tierCell}>
                          <span className={styles.tierCellLabel}>Кол-во</span>
                          <input type="number" min={sold || 1} placeholder="100" value={t.total}
                            onChange={(e) => updateTier(i, { total: e.target.value })} />
                        </div>
                        <div className={styles.tierSide}>
                          {existing ? (
                            <label className={styles.tierToggle}>
                              <input type="checkbox" checked={t.is_open !== false}
                                onChange={(e) => updateTier(i, { is_open: e.target.checked })} />
                              Продажи открыты
                            </label>
                          ) : (
                            form.tiers.length > 1 && (
                              <button type="button" onClick={() => removeTier(i)} title="Удалить тариф" className={styles.tierRemove}>
                                <RiCloseLine />
                              </button>
                            )
                          )}
                        </div>
                      </div>
                      <input
                        className={`${styles.tierDesc}${descOver ? ' ' + styles.tierDescInvalid : ''}`}
                        placeholder="Описание тарифа (необязательно)"
                        value={t.description}
                        onChange={(e) => updateTier(i, { description: e.target.value })}
                      />
                      <div className={styles.tierMeta}>
                        <span className={descOver ? styles.tierMetaOver : undefined}>
                          {descOver ? `Превышен лимит описания: ${descLen}/${MAX_TIER_DESC}` : `${descLen}/${MAX_TIER_DESC}`}
                        </span>
                        {sold > 0 && <span>Продано: {sold} — меньше нельзя</span>}
                      </div>
                    </div>
                  )
                })}
              </div>
              <button type="button" onClick={addTier} className={styles.addTierBtn}>
                <RiAddLine /> Добавить тариф
              </button>
              {fieldErrors.tiers && (
                <div className={styles.fieldError}>{fieldErrors.tiers}</div>
              )}
            </div>
            )}

            {isPast ? (
              <div className={styles.submitDisabled}>
                Событие завершено — сохранение невозможно
              </div>
            ) : (
              <button type="submit" className={styles.submit} disabled={submitting}>
                {submitting
                  ? isEdit ? 'Сохраняем…' : 'Создаём…'
                  : isEdit ? 'Сохранить' : 'Создать'}
              </button>
            )}
          </form>

          {/* Превью */}
          <div className={styles.previewCol}>
            <div className={styles.previewLabel}>Предпросмотр</div>
            <EventPreview
              form={form}
              startsAtTime={startsAtTime}
              cashbackPercent={cashbackPercent}
              brandName={brandName}
              isPast={isPast}
              showTiers={showTierEditor}
            />
          </div>
        </div>
      )}

      {showDeleteModal && (
        <DeleteConfirmModal
          onConfirm={handleDelete}
          onCancel={() => setShowDeleteModal(false)}
          loading={deleting}
          isPublished={isPublished}
        />
      )}
    </div>
  )
}
