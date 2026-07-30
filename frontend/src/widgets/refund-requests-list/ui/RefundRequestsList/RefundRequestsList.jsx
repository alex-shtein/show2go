/** Список заявок на возврат билетов: компактные разворачиваемые карточки, фильтр по статусу. */
import { useState, useRef, useEffect } from 'react'
import {
  RiTicket2Line, RiCalendarLine, RiInboxLine, RiMailLine,
  RiRefund2Line, RiMessage2Line, RiUser3Line, RiBankLine,
  RiTimeLine, RiCheckboxCircleLine, RiCloseCircleLine, RiArrowDownSLine,
} from 'react-icons/ri'
import {
  getRefundRequests, confirmRefundRequest, rejectRefundRequest,
} from '../../../../entities/ticket/api/admin'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { CopyableId } from '../../../../shared/ui/CopyableId'
import { formatDateTime } from '../../../../shared/lib/dateUtils'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { Tabs } from '../../../../shared/ui/Tabs'
import { RequestsSkeleton } from '../../../organizer-requests-list/ui/RequestsSkeleton/RequestsSkeleton'
import styles from './RefundRequestsList.module.css'

const TABS = [
  { key: 'new',       label: 'Новые',          icon: <RiTimeLine /> },
  { key: 'confirmed', label: 'Подтверждённые', icon: <RiCheckboxCircleLine /> },
  { key: 'rejected',  label: 'Отклонённые',    icon: <RiCloseCircleLine /> },
]

function RejectForm({ request, onDone, onCancel }) {
  const [comment, setComment] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      await rejectRefundRequest(request.id, comment || null)
      onDone()
    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  return (
    <form className={styles.rejectForm} onSubmit={handleSubmit}>
      <div className={styles.rejectTitle}>Отклонить возврат</div>
      {error && <div className={styles.inlineError}>{error}</div>}
      <div>
        <label className={styles.rejectLabel}>Причина отклонения</label>
        <textarea
          value={comment}
          onChange={e => setComment(e.target.value)}
          rows={3}
          placeholder="Укажите причину (необязательно)…"
        />
      </div>
      <div className={styles.rejectButtons}>
        <button className={styles.btnReject} type="submit" disabled={loading}>
          {loading ? 'Отклоняем…' : 'Отклонить'}
        </button>
        <button className={styles.btnSecondary} type="button" onClick={onCancel}>
          Отмена
        </button>
      </div>
    </form>
  )
}

/** Расшифровка платежа: кто, сколько (₽/ShowCash), когда, ID для ЛК банка. */
function PaymentDetails({ payment }) {
  if (!payment) return null
  return (
    <div className={styles.payment}>
      <div className={styles.paymentTitle}>
        <RiBankLine />
        Платёж
      </div>
      <div className={styles.paymentGrid}>
        {payment.buyer_name && (
          <span className={styles.paymentCell}><RiUser3Line />{payment.buyer_name}</span>
        )}
        <span>Картой: <b>{Number(payment.amount_rub).toLocaleString('ru-RU')} ₽</b></span>
        <span>ShowCash: <b>{Number(payment.showcash_applied).toLocaleString('ru-RU')}</b></span>
        {payment.tier_name && <span>Тариф: {payment.tier_name}</span>}
        {payment.paid_at && <span>Оплачен: {formatDateTime(payment.paid_at)}</span>}
      </div>
      {payment.order_id && <CopyableId label="ID заказа (поиск в ЛК банка)" value={payment.order_id} />}
      {payment.bank_order_id && <CopyableId label="orderId банка" value={payment.bank_order_id} />}
      {!payment.order_id && (
        <div className={styles.paymentNote}>Оплачен полностью ShowCash — банковского платежа нет</div>
      )}
    </div>
  )
}

function RefundCard({ request, tab, onPulse, onRemove }) {
  const [open, setOpen] = useState(false)
  const [action, setAction] = useState(null)
  const [confirming, setConfirming] = useState(false)
  const [confirmError, setConfirmError] = useState(null)
  const [resolved, setResolved] = useState(null)   // null | 'confirmed' | 'rejected'
  const [leaving, setLeaving] = useState(false)

  // Успешное действие: показываем баннер + «+1» на вкладке, затем схлопываем
  function resolve(type) {
    setResolved(type)
    onPulse(type)
    setTimeout(() => setLeaving(true), 900)
  }

  function handleTransitionEnd(e) {
    if (leaving && e.propertyName === 'grid-template-rows') onRemove(request.id)
  }

  async function handleConfirm() {
    setConfirming(true)
    setConfirmError(null)
    try {
      await confirmRefundRequest(request.id)
      resolve('confirmed')
    } catch (err) {
      setConfirmError(err.message)
      setConfirming(false)
    }
  }

  return (
    <div
      className={`${styles.cardWrap}${leaving ? ' ' + styles.cardWrapLeaving : ''}`}
      onTransitionEnd={handleTransitionEnd}
    >
      <div className={styles.cardWrapInner}>
        <div className={`${styles.card}${open && !resolved ? ' ' + styles.cardOpen : ''}${
          resolved === 'confirmed' ? ' ' + styles.tintConfirmed : resolved === 'rejected' ? ' ' + styles.tintRejected : ''
        }`}>
          {resolved ? (
            <div className={`${styles.resolvedBanner} ${resolved === 'confirmed' ? styles.resolvedConfirmed : styles.resolvedRejected}`}>
              {resolved === 'confirmed'
                ? <><RiCheckboxCircleLine /> Возврат подтверждён</>
                : <><RiCloseCircleLine /> Заявка отклонена</>}
            </div>
          ) : (
            <>
              <button className={styles.header} onClick={() => setOpen(o => !o)} aria-expanded={open}>
                <div className={styles.headMain}>
                  <div className={styles.title}>
                    <RiTicket2Line />
                    {request.event_title || 'Билет'}
                  </div>
                  <div className={styles.subMeta}>
                    <span><RiRefund2Line /><span className={styles.amount}>{Number(request.amount_rub).toLocaleString('ru-RU')} ₽</span></span>
                    <span><RiCalendarLine />{formatDateTime(request.created_at)}</span>
                  </div>
                </div>
                <RiArrowDownSLine className={`${styles.chevron}${open ? ' ' + styles.chevronOpen : ''}`} />
              </button>

              <div className={`${styles.body}${open ? ' ' + styles.bodyOpen : ''}`}>
                <div className={styles.bodyInner}>
                  <div className={styles.bodyPad}>
                    {request.buyer_email && (
                      <div className={styles.email}>
                        <RiMailLine />
                        <a href={`mailto:${request.buyer_email}`} className={styles.emailLink}>{request.buyer_email}</a>
                      </div>
                    )}

                    <PaymentDetails payment={request.payment} />

                    {request.reason && (
                      <div className={styles.note}>
                        <div className={styles.noteLabel}><RiMessage2Line />Причина от покупателя</div>
                        <div className={styles.noteText}>{request.reason}</div>
                      </div>
                    )}

                    {request.admin_comment && (
                      <div className={`${styles.note} ${styles.noteAdmin}`}>
                        <div className={styles.noteLabel}>Комментарий администратора</div>
                        <div className={styles.noteText}>{request.admin_comment}</div>
                      </div>
                    )}

                    {confirmError && <div className={styles.inlineError}>{confirmError}</div>}

                    {tab === 'new' && action === null && (
                      <div className={styles.actions}>
                        <button className={styles.btnApprove} onClick={handleConfirm} disabled={confirming}>
                          {confirming ? 'Возвращаем…' : 'Подтвердить возврат'}
                        </button>
                        <button className={styles.btnReject} onClick={() => setAction('reject')}>
                          Отклонить
                        </button>
                      </div>
                    )}

                    {action === 'reject' && (
                      <RejectForm request={request} onDone={() => resolve('rejected')} onCancel={() => setAction(null)} />
                    )}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

const PULSE_TAB_INDEX = { confirmed: 1, rejected: 2 }

export function RefundRequestsList() {
  const [tab, setTab] = useState('new')
  const [removed, setRemoved] = useState(() => new Set())
  const [pulse, setPulse] = useState(null)   // { type, key }
  const [pulseX, setPulseX] = useState(0)
  const tabsWrapRef = useRef(null)

  const { items: requests, loading, error, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    ({ limit, offset }) => getRefundRequests({ status: tab, limit, offset }),
    [tab],
  )

  // Смена вкладки — сбрасываем локально скрытые
  useEffect(() => { setRemoved(new Set()) }, [tab])

  // Позиционируем «+1» по центру целевой вкладки
  useEffect(() => {
    if (!pulse) return
    const btn = tabsWrapRef.current?.querySelectorAll('button')?.[PULSE_TAB_INDEX[pulse.type]]
    if (btn) setPulseX(btn.offsetLeft + btn.offsetWidth / 2)
  }, [pulse])

  const displayed = requests.filter(r => !removed.has(r.id))

  function firePulse(type) {
    setPulse(p => ({ type, key: (p?.key ?? 0) + 1 }))
  }

  return (
    <div className="app-main-body">
      <div className={styles.tabsWrap} ref={tabsWrapRef}>
        <Tabs tabs={TABS} value={tab} onChange={setTab} />
        {pulse && (
          <span
            key={pulse.key}
            className={`${styles.floatPlus} ${pulse.type === 'confirmed' ? styles.floatPlusConfirmed : styles.floatPlusRejected}`}
            style={{ left: pulseX }}
            onAnimationEnd={() => setPulse(null)}
          >
            +1
          </span>
        )}
      </div>

      <div className={styles.wrap}>
        {loading && <RequestsSkeleton />}
        {error && <div className={styles.error}>{error}</div>}

        {!loading && !error && displayed.length === 0 && (
          <EmptyState icon={<RiInboxLine />} title="Нет заявок" />
        )}

        {!loading && !error && displayed.length > 0 && (
          <div className={styles.list}>
            {displayed.map(r => (
              <RefundCard
                key={r.id}
                request={r}
                tab={tab}
                onPulse={firePulse}
                onRemove={id => setRemoved(s => new Set(s).add(id))}
              />
            ))}
          </div>
        )}

        {!loading && !error && hasMore && <ShowMoreButton onClick={loadMore} loading={loadingMore} />}
      </div>
    </div>
  )
}
