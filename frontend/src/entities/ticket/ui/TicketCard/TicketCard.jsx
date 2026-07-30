/** Карточка билета с flip-анимацией (лицо + меню действий / чистый QR-оборот). */
import { useState, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { QRCodeSVG } from 'qrcode.react'
import { RiCalendarLine, RiMapPinLine, RiMore2Fill, RiInformationLine, RiRefund2Line, RiTimeLine } from 'react-icons/ri'
import { eventPosterStyle } from '../../../../shared/lib/posterGradient'
import { formatDateShort } from '../../../../shared/lib/dateUtils'
import { ConfirmModal } from '../../../../shared/ui/ConfirmModal'
import { useClickOutside } from '../../../../shared/lib/hooks/useClickOutside'
import { requestRefund } from '../../api/user'
import styles from './TicketCard.module.css'

/**
 * @param {{ ticket: object, event: object|undefined, cashbackPercent?: number,
 *           refundStatus?: 'new'|'confirmed'|'rejected', onRefundRequested?: () => void }} props
 */
export function TicketCard({ ticket, event, cashbackPercent = 0, refundStatus, onRefundRequested }) {
  const [flipped, setFlipped] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [refundReason, setRefundReason] = useState('')
  const navigate = useNavigate()
  const menuRef = useRef(null)
  const submittedRef = useRef(false)
  useClickOutside(menuRef, useCallback(() => setMenuOpen(false), []))

  const isCanceled = event?.status === 'canceled'
  const isRefunded = ticket.is_refunded
  const pendingRefund = refundStatus === 'new'
  // Событие началось, билет не погашен и не возвращён — «Неиспользован»
  const eventStarted = event?.starts_at ? new Date(event.starts_at) <= new Date() : false
  const isMissed = eventStarted && !ticket.is_used && !isRefunded && !isCanceled
  const isDimmed = ticket.is_used || isCanceled || isRefunded || isMissed

  const bannerStyle = eventPosterStyle(event ?? { id: ticket.event_id })

  const statusClass = isCanceled
    ? 'statusCanceled'
    : isRefunded || ticket.is_used || isMissed
      ? 'statusUsed'
      : 'statusActive'
  const statusLabel = isCanceled
    ? 'Отменено'
    : isRefunded
      ? 'Возвращён'
      : ticket.is_used
        ? 'Использован'
        : isMissed
          ? 'Неиспользован'
          : 'Активен'

  // Вернуть можно неиспользованный, невозвращённый билет без активной заявки —
  // и только до начала мероприятия (после starts_at возврат недоступен).
  const canRefund = !ticket.is_used && !isRefunded && !isCanceled && !pendingRefund && !eventStarted

  // Тариф показываем, только если у события был выбор (>1 тарифа).
  const showTier = Boolean(ticket.tier_name) && (event?.tier_count ?? 1) > 1

  // Модалка сама awaits это и показывает успех/ошибку; бросаем исключение при ошибке.
  // Статус обновляем при закрытии модалки — чтобы бейдж «На рассмотрении»
  // проявился с анимацией на уже открытой карточке.
  async function submitRefund() {
    await requestRefund(ticket.id, refundReason.trim())
    submittedRef.current = true
  }

  function handleModalClose() {
    setConfirmOpen(false)
    setRefundReason('')
    if (submittedRef.current) {
      submittedRef.current = false
      onRefundRequested?.()  // обновит статус → в ⋮ появится «Возврат на рассмотрении»
    }
  }

  return (
    <div className={styles.outer} onClick={() => setFlipped(f => !f)}>
      <div className={`${styles.flipper}${flipped ? ` ${styles.flipped}` : ''}`}>

        {/* Лицо */}
        <div className={`${styles.face} ${styles.faceFront}`}>
          <div className={styles.cover}>
            <div className={styles.coverBg} style={bannerStyle} />
            <div className={styles.coverGradient} />
            <span className={`${styles.statusBadge} ${styles[statusClass]}`}>{statusLabel}</span>
            <span className={styles.priceBadge}>
              {Number(ticket.price_paid).toLocaleString('ru-RU')} ₽
            </span>
            {showTier && <span className={styles.tierBadge}>{ticket.tier_name}</span>}
          </div>

          {/* Меню действий (три точки) */}
          <div className={styles.menu} ref={menuRef}>
            <button
              type="button"
              className={styles.menuBtn}
              aria-label="Действия"
              onClick={e => { e.stopPropagation(); setMenuOpen(o => !o) }}
            >
              <RiMore2Fill />
            </button>
            {menuOpen && (
              <div className={styles.menuDropdown} onClick={e => e.stopPropagation()}>
                <button
                  type="button"
                  className={styles.menuItem}
                  onClick={() => {
                    setMenuOpen(false)
                    navigate(`/events/${ticket.event_id}`, { state: { from: 'tickets' } })
                  }}
                >
                  <RiInformationLine /> Подробнее о событии
                </button>
                {canRefund && (
                  <button
                    type="button"
                    className={`${styles.menuItem} ${styles.menuItemDanger}`}
                    onClick={() => { setMenuOpen(false); setConfirmOpen(true) }}
                  >
                    <RiRefund2Line /> Вернуть билет
                  </button>
                )}
                {pendingRefund && (
                  <div className={styles.menuItemDisabled}>
                    <RiTimeLine /> Возврат на рассмотрении
                  </div>
                )}
              </div>
            )}
          </div>
          <div className={styles.body}>
            <div className={styles.title}>{event?.title ?? '…'}</div>
            {(event?.categories?.length > 0 || event?.age_restriction || cashbackPercent > 0) && (
              <div className={styles.cats}>
                {event?.categories?.length > 0 && (
                  <span className={styles.cat}>{event.categories[0]}</span>
                )}
                {event?.age_restriction && (
                  <span className={styles.ageBadge}>{event.age_restriction}</span>
                )}
                {cashbackPercent > 0 && (
                  <span className={styles.cashbackBadge}>{cashbackPercent}% кэшбэк</span>
                )}
              </div>
            )}
            <ul className={styles.metaList}>
              {event?.starts_at && (
                <li className={styles.metaItem}>
                  <RiCalendarLine />
                  {formatDateShort(event.starts_at)}
                </li>
              )}
              {(event?.city || event?.venue_address) && (
                <li className={styles.metaItem}>
                  <RiMapPinLine />
                  <span className={styles.metaText}>{[event.city, event.venue_address].filter(Boolean).join(', ')}</span>
                </li>
              )}
            </ul>
          </div>
        </div>

        {/* Оборот — только QR */}
        <div className={`${styles.face} ${styles.faceBack}`}>
          <div className={styles.backQrWrap}>
            <div className={`${styles.backQr}${isDimmed ? ` ${styles.backQrUsed}` : ''}`}>
              <QRCodeSVG value={ticket.qr_token} size={200} bgColor="#ffffff" fgColor="#000000" />
            </div>
          </div>
        </div>

      </div>

      {confirmOpen && (
        <ConfirmModal
          title="Вернуть билет?"
          text="Заявка на возврат уйдёт на рассмотрение администратору. После подтверждения деньги и ShowCash вернутся, билет станет недействительным."
          confirmLabel="Оформить возврат"
          cancelLabel="Отмена"
          danger
          successTitle="Заявка отправлена"
          successText="Возврат на рассмотрении у администратора."
          onConfirm={submitRefund}
          onCancel={handleModalClose}
          confirmDisabled={!refundReason.trim()}
        >
          <textarea
            className={styles.refundReason}
            placeholder="Причина возврата (обязательно)"
            value={refundReason}
            onChange={e => setRefundReason(e.target.value)}
            rows={3}
            maxLength={500}
            autoFocus
          />
        </ConfirmModal>
      )}
    </div>
  )
}
