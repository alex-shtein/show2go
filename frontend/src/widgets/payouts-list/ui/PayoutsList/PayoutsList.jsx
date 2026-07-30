/** Раздел «Выплаты» (этап В) — информационный.
 *  Прошедшие / Ожидаемые / Выплаченные. Кнопка «Выплачено» — памятка менеджера
 *  (денег не двигает): событие уезжает во «Выплаченные» с анимацией. */
import { useEffect, useRef, useState } from 'react'
import {
  RiInboxLine, RiCalendarLine, RiTicket2Line, RiBankLine, RiAlertLine,
  RiArrowDownSLine, RiHistoryLine, RiTimeLine, RiCheckboxCircleLine,
  RiCheckLine, RiArrowGoBackLine,
} from 'react-icons/ri'
import {
  getPayoutEvents, getEventAgentReport, markPayoutPaid, unmarkPayoutPaid,
} from '../../../../entities/ticket/api/admin'
import { formatDateTime } from '../../../../shared/lib/dateUtils'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { Tabs } from '../../../../shared/ui/Tabs'
import { Skeleton } from '../../../../shared/ui/Skeleton'
import { CopyableId } from '../../../../shared/ui/CopyableId'
import styles from './PayoutsList.module.css'

const TABS = [
  { key: 'finished', label: 'Прошедшие',   icon: <RiHistoryLine /> },
  { key: 'upcoming', label: 'Ожидаемые',    icon: <RiTimeLine /> },
  { key: 'paid',     label: 'Выплаченные',  icon: <RiCheckboxCircleLine /> },
]

// Куда всплывает «+1»: отметили выплаченным → «Выплаченные» (2); вернули → «Прошедшие» (0)
const PULSE_TAB_INDEX = { paid: 2, back: 0 }

const rub = (v) => `${Number(v).toLocaleString('ru-RU', { minimumFractionDigits: 2 })} ₽`

export function PayoutsList() {
  const [tab, setTab] = useState('finished')
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [removed, setRemoved] = useState(() => new Set())
  const [pulse, setPulse] = useState(null)   // { type: 'paid'|'back', key }
  const [pulseX, setPulseX] = useState(0)
  const tabsWrapRef = useRef(null)

  useEffect(() => {
    let alive = true
    setLoading(true)
    setError(null)
    setRemoved(new Set())
    getPayoutEvents({ onlyFinished: tab !== 'upcoming' })
      .then((data) => {
        if (!alive) return
        const filtered =
          tab === 'upcoming' ? data.filter((e) => !e.is_finished)
          : tab === 'paid'   ? data.filter((e) => e.is_paid)
          : data.filter((e) => !e.is_paid)          // finished & не выплачено
        setEvents(filtered)
      })
      .catch((e) => { if (alive) setError(e.message) })
      .finally(() => { if (alive) setLoading(false) })
    return () => { alive = false }
  }, [tab])

  useEffect(() => {
    if (!pulse) return
    const btn = tabsWrapRef.current?.querySelectorAll('button')?.[PULSE_TAB_INDEX[pulse.type]]
    if (btn) setPulseX(btn.offsetLeft + btn.offsetWidth / 2)
  }, [pulse])

  const displayed = events.filter((e) => !removed.has(e.event_id))
  const totalToPay = displayed.reduce((s, e) => s + Number(e.to_pay || 0), 0)
  const summaryLabel =
    tab === 'finished' ? 'Всего к выплате' : tab === 'upcoming' ? 'Прогноз к выплате' : 'Всего выплачено'

  function firePulse(type) {
    setPulse((p) => ({ type, key: (p?.key ?? 0) + 1 }))
  }

  return (
    <div className="app-main-body">
      <div className={styles.tabsWrap} ref={tabsWrapRef}>
        <Tabs tabs={TABS} value={tab} onChange={setTab} />
        {pulse && (
          <span
            key={pulse.key}
            className={`${styles.floatPlus}${pulse.type === 'back' ? ' ' + styles.floatPlusBack : ''}`}
            style={{ left: pulseX }}
            onAnimationEnd={() => setPulse(null)}
          >
            +1
          </span>
        )}
      </div>

      <div className={styles.wrap}>
        {loading && (
          <div className={styles.skeletonList}>
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className={styles.skeletonCard} radius={12} />
            ))}
          </div>
        )}

        {error && <div className={styles.error}>{error}</div>}

        {!loading && !error && displayed.length > 0 && (
          <div className={styles.summary}>
            <span className={styles.summaryLabel}>{summaryLabel}</span>
            <span className={styles.summaryRight}>
              <span className={styles.summaryValue}>{rub(totalToPay)}</span>
              <span className={styles.summaryCount}>· {displayed.length} событий</span>
            </span>
          </div>
        )}

        {!loading && !error && displayed.length === 0 && (
          <EmptyState
            icon={<RiInboxLine />}
            title={
              tab === 'finished' ? 'Прошедших событий к выплате нет'
              : tab === 'upcoming' ? 'Ожидаемых событий с продажами нет'
              : 'Выплаченных событий пока нет'
            }
            subtitle={tab === 'paid' ? 'Отмечайте события как выплаченные — они появятся здесь.' : 'Как только по событию появятся продажи, оно попадёт сюда.'}
          />
        )}

        {!loading && !error && displayed.length > 0 && (
          <div className={styles.list}>
            {displayed.map((e) => (
              <PayoutCard
                key={e.event_id}
                event={e}
                tab={tab}
                onPulse={firePulse}
                onRemove={(id) => setRemoved((s) => new Set(s).add(id))}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function PayoutCard({ event, tab, onPulse, onRemove }) {
  const [open, setOpen] = useState(false)
  const [report, setReport] = useState(null)
  const [loadingReport, setLoadingReport] = useState(false)
  const [busy, setBusy] = useState(false)
  const [resolved, setResolved] = useState(null)   // null | 'paid' | 'unpaid'
  const [leaving, setLeaving] = useState(false)

  function toggle() {
    const next = !open
    setOpen(next)
    if (next && !report) {
      setLoadingReport(true)
      getEventAgentReport(event.event_id).then(setReport).finally(() => setLoadingReport(false))
    }
  }

  function resolve(type, pulseType) {
    setResolved(type)
    onPulse(pulseType)
    setTimeout(() => setLeaving(true), 900)
  }

  function handleTransitionEnd(e) {
    if (leaving && e.propertyName === 'grid-template-rows') onRemove(event.event_id)
  }

  async function markPaid() {
    setBusy(true)
    try { await markPayoutPaid(event.event_id); resolve('paid', 'paid') }
    catch { setBusy(false) }
  }

  async function unmark() {
    setBusy(true)
    try { await unmarkPayoutPaid(event.event_id); resolve('unpaid', 'back') }
    catch { setBusy(false) }
  }

  return (
    <div
      className={`${styles.cardWrap}${leaving ? ' ' + styles.cardWrapLeaving : ''}`}
      onTransitionEnd={handleTransitionEnd}
    >
      <div className={styles.cardWrapInner}>
        <div className={`${styles.card}${resolved === 'paid' ? ' ' + styles.tintPaid : ''}${open && !resolved ? ' ' + styles.cardOpen : ''}`}>
          {resolved ? (
            <div className={`${styles.resolvedBanner}${resolved === 'unpaid' ? ' ' + styles.resolvedBannerBack : ''}`}>
              {resolved === 'paid'
                ? <><RiCheckboxCircleLine /> Отмечено выплаченным</>
                : <><RiArrowGoBackLine /> Возвращено в невыплаченные</>}
            </div>
          ) : (
            <>
              <button type="button" className={styles.head} onClick={toggle} aria-expanded={open}>
                <div className={styles.headMain}>
                  <div className={styles.title}>{event.event_title}</div>
                  <div className={styles.subMeta}>
                    <span><RiCalendarLine /> {formatDateTime(event.starts_at)}</span>
                    {event.organizer_brand && <span>· {event.organizer_brand}</span>}
                    {event.pending_refunds > 0 && (
                      <span className={styles.badgeWarn}><RiAlertLine /> возвраты: {event.pending_refunds}</span>
                    )}
                  </div>
                </div>
                <div className={styles.nums}>
                  <span className={styles.sold}><RiTicket2Line /> {event.total_sold}</span>
                  <span className={styles.toPayWrap}>
                    <span className={styles.toPayLabel}>{tab === 'paid' ? 'Выплачено' : 'К выплате'}</span>
                    <span className={styles.toPay}>{rub(event.to_pay)}</span>
                  </span>
                  <RiArrowDownSLine className={`${styles.chevron}${open ? ' ' + styles.chevronOpen : ''}`} />
                </div>
              </button>

              <div className={`${styles.bodyGrid}${open ? ' ' + styles.bodyGridOpen : ''}`}>
                <div className={styles.bodyInner}>
                  <div className={styles.bodyPad}>
                    {loadingReport && <div className={styles.muted}>Загрузка отчёта…</div>}
                    {report && <AgentReport report={report} />}

                    {tab === 'finished' && (
                      <div className={styles.payActions}>
                        <button className={styles.btnPaid} onClick={markPaid} disabled={busy}>
                          <RiCheckLine /> {busy ? 'Отмечаем…' : 'Выплачено'}
                        </button>
                      </div>
                    )}
                    {tab === 'paid' && (
                      <div className={styles.payActions}>
                        <button className={styles.btnUnmark} onClick={unmark} disabled={busy}>
                          <RiArrowGoBackLine /> {busy ? 'Возвращаем…' : 'Вернуть в невыплаченные'}
                        </button>
                      </div>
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

function AgentReport({ report }) {
  return (
    <>
      <div className={styles.tableScroll}>
        <table className={styles.table}>
          <thead>
            <tr><th>Тариф</th><th>Цена</th><th>Продано</th><th>Возвраты</th><th>Сумма</th></tr>
          </thead>
          <tbody>
            {report.lines.map((l) => (
              <tr key={l.tier_id || l.tier_name}>
                <td>{l.tier_name || 'Стандарт'}</td>
                <td>{rub(l.price)}</td>
                <td>{l.sold}</td>
                <td>{l.refunded || '—'}</td>
                <td>{rub(l.subtotal)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className={styles.totals}>
        <div><span>Выручка (по невозвращённым)</span><b>{rub(report.gross_revenue)}</b></div>
        <div><span>Комиссия площадки {report.commission_percent}%</span><b className={styles.neg}>−{rub(report.commission_amount)}</b></div>
        <div className={styles.toPayRow}><span>К выплате организатору</span><b>{rub(report.to_pay)}</b></div>
      </div>

      {report.pending_refunds > 0 && (
        <div className={styles.warnBox}>
          <RiAlertLine />
          <span>
            По событию есть нерассмотренные заявки на возврат ({report.pending_refunds}).
            Сумма к выплате может измениться — разберите возвраты перед переводом.
          </span>
        </div>
      )}

      <OrganizerRequisites organizer={report.organizer} />
    </>
  )
}

function OrganizerRequisites({ organizer: o }) {
  if (!o) return null
  const profileHref = o.account_id ? `/organizers/${o.account_id}` : undefined

  return (
    <div className={styles.requisites}>
      <div className={styles.reqHead}>
        <RiBankLine /> Реквизиты для перевода
      </div>

      {!o.has_requisites ? (
        <div className={styles.reqEmpty}>
          <RiAlertLine />
          <span>Реквизиты не заполнены — выплату не оформить, запросите у организатора «{o.brand_name}».</span>
        </div>
      ) : (
        <div className={styles.reqGrid}>
          <div className={styles.reqCell}>
            <span>Получатель</span>
            <CopyableId value={o.legal_name || o.brand_name} href={profileHref} mono={false} />
          </div>
          {o.inn && <div className={styles.reqCell}><span>ИНН</span><CopyableId value={o.inn} /></div>}
          {o.kpp && <div className={styles.reqCell}><span>КПП</span><CopyableId value={o.kpp} /></div>}
          {o.bank_name && <div className={styles.reqCell}><span>Банк</span><span className={styles.reqValue}>{o.bank_name}</span></div>}
          <div className={styles.reqCell}><span>Счёт</span><CopyableId value={o.settlement_account} /></div>
          <div className={styles.reqCell}><span>БИК</span><CopyableId value={o.bik} /></div>
        </div>
      )}
    </div>
  )
}
