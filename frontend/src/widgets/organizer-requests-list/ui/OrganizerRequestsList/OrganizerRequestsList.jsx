/** Список заявок на организаторов: компактные разворачиваемые карточки, фильтр по статусу. */
import { useState, useRef, useEffect } from 'react'
import {
  RiBuilding4Line, RiCalendarLine, RiInboxLine,
  RiUser3Line, RiMailLine, RiGovernmentLine, RiMessage2Line,
  RiTimeLine, RiCheckboxCircleLine, RiCloseCircleLine,
  RiBankLine, RiArrowDownSLine, RiAlertLine,
} from 'react-icons/ri'
import { getOrganizerRequests, approveRequest, rejectRequest } from '../../../../entities/organizer/api/admin'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { CopyableId } from '../../../../shared/ui/CopyableId'
import { formatDateTime } from '../../../../shared/lib/dateUtils'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { Tabs } from '../../../../shared/ui/Tabs'
import { RequestsSkeleton } from '../RequestsSkeleton/RequestsSkeleton'
import styles from './OrganizerRequestsList.module.css'

const TABS = [
  { key: 'pending',  label: 'На рассмотрении', icon: <RiTimeLine /> },
  { key: 'approved', label: 'Подтверждённые',  icon: <RiCheckboxCircleLine /> },
  { key: 'rejected', label: 'Отклонённые',     icon: <RiCloseCircleLine /> },
]

// Куда всплывает «+1»: одобрили → «Подтверждённые» (1); отклонили → «Отклонённые» (2)
const PULSE_TAB_INDEX = { approved: 1, rejected: 2 }

/** Реквизиты для выплаты — менеджер по ним переводит выручку из 1С/СБИС. */
function PayoutRequisites({ request }) {
  const { legal_name, kpp, settlement_account, bik, bank_name, inn } = request
  const hasAny = legal_name || settlement_account || bik || bank_name
  const ready = Boolean(legal_name && settlement_account && bik)

  return (
    <div className={styles.requisites}>
      <div className={styles.reqHead}><RiBankLine /> Реквизиты для выплат</div>

      {!hasAny ? (
        <div className={styles.reqEmpty}>
          Не указаны — выплату по этому организатору собрать нельзя, реквизиты нужно запросить отдельно.
        </div>
      ) : (
        <>
          <div className={styles.reqGrid}>
            {legal_name && <div className={styles.reqCell}><span>Получатель</span><CopyableId value={legal_name} mono={false} /></div>}
            {inn && <div className={styles.reqCell}><span>ИНН</span><CopyableId value={inn} /></div>}
            {kpp && <div className={styles.reqCell}><span>КПП</span><CopyableId value={kpp} /></div>}
            {bank_name && <div className={styles.reqCell}><span>Банк</span><span className={styles.reqValue}>{bank_name}</span></div>}
            {settlement_account && <div className={styles.reqCell}><span>Счёт</span><CopyableId value={settlement_account} /></div>}
            {bik && <div className={styles.reqCell}><span>БИК</span><CopyableId value={bik} /></div>}
          </div>
          {!ready && (
            <div className={styles.reqWarn}>
              <RiAlertLine /> Неполные: для перевода нужны получатель, счёт и БИК
            </div>
          )}
        </>
      )}
    </div>
  )
}

function RejectForm({ request, onDone, onCancel }) {
  const [comment, setComment] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      await rejectRequest(request.id, { admin_comment: comment })
      onDone()
    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  return (
    <form className={styles.rejectForm} onSubmit={handleSubmit}>
      <div className={styles.rejectTitle}>Отклонить заявку</div>
      {error && <div className={styles.inlineError}>{error}</div>}
      <div>
        <label className={styles.rejectLabel}>Причина отклонения</label>
        <textarea value={comment} onChange={e => setComment(e.target.value)} rows={3}
          placeholder="Укажите причину (необязательно)…" />
      </div>
      <div className={styles.rejectButtons}>
        <button className={styles.btnReject} type="submit" disabled={loading}>
          {loading ? 'Отклоняем…' : 'Отклонить'}
        </button>
        <button className={styles.btnSecondary} type="button" onClick={onCancel}>Отмена</button>
      </div>
    </form>
  )
}

function RequestCard({ request, tab, onPulse, onRemove }) {
  const [open, setOpen] = useState(false)
  const [action, setAction] = useState(null)
  const [approving, setApproving] = useState(false)
  const [approveError, setApproveError] = useState(null)
  const [resolved, setResolved] = useState(null)   // null | 'approved' | 'rejected'
  const [leaving, setLeaving] = useState(false)

  function resolve(type) {
    setResolved(type)
    onPulse(type)
    setTimeout(() => setLeaving(true), 900)
  }

  function handleTransitionEnd(e) {
    if (leaving && e.propertyName === 'grid-template-rows') onRemove(request.id)
  }

  async function handleApprove() {
    setApproving(true)
    setApproveError(null)
    try {
      await approveRequest(request.id)
      resolve('approved')
    } catch (err) {
      setApproveError(err.message)
      setApproving(false)
    }
  }

  return (
    <div
      className={`${styles.cardWrap}${leaving ? ' ' + styles.cardWrapLeaving : ''}`}
      onTransitionEnd={handleTransitionEnd}
    >
      <div className={styles.cardWrapInner}>
        <div className={`${styles.card}${
          resolved === 'approved' ? ' ' + styles.tintApproved : resolved === 'rejected' ? ' ' + styles.tintRejected : ''
        }${open && !resolved ? ' ' + styles.cardOpen : ''}`}>
          {resolved ? (
            <div className={`${styles.resolvedBanner} ${resolved === 'approved' ? styles.resolvedApproved : styles.resolvedRejected}`}>
              {resolved === 'approved'
                ? <><RiCheckboxCircleLine /> Заявка одобрена</>
                : <><RiCloseCircleLine /> Заявка отклонена</>}
            </div>
          ) : (
            <>
              <button className={styles.header} onClick={() => setOpen(o => !o)} aria-expanded={open}>
                <div className={styles.headMain}>
                  <div className={styles.title}><RiBuilding4Line />{request.brand_name}</div>
                  <div className={styles.subMeta}>
                    {request.account_name && <span><RiUser3Line />{request.account_name}</span>}
                    {request.inn && <span><RiGovernmentLine />ИНН {request.inn}</span>}
                    <span><RiCalendarLine />{formatDateTime(request.created_at)}</span>
                  </div>
                </div>
                <RiArrowDownSLine className={`${styles.chevron}${open ? ' ' + styles.chevronOpen : ''}`} />
              </button>

              <div className={`${styles.body}${open ? ' ' + styles.bodyOpen : ''}`}>
                <div className={styles.bodyInner}>
                  <div className={styles.bodyPad}>
                    {request.account_email && (
                      <div className={styles.applicant}>
                        <div className={styles.applicantRow}>
                          <RiMailLine />
                          <a href={`mailto:${request.account_email}`} className={styles.emailLink}>{request.account_email}</a>
                        </div>
                      </div>
                    )}

                    <PayoutRequisites request={request} />

                    {request.description && (
                      <div className={styles.note}>
                        <div className={styles.noteLabel}><RiMessage2Line />Комментарий заявителя</div>
                        <div className={styles.noteText}>{request.description}</div>
                      </div>
                    )}

                    {request.admin_comment && (
                      <div className={`${styles.note} ${styles.noteAdmin}`}>
                        <div className={styles.noteLabel}>Комментарий администратора</div>
                        <div className={styles.noteText}>{request.admin_comment}</div>
                      </div>
                    )}

                    {approveError && <div className={styles.inlineError}>{approveError}</div>}

                    {tab === 'pending' && action === null && (
                      <div className={styles.actions}>
                        <button className={styles.btnApprove} onClick={handleApprove} disabled={approving}>
                          {approving ? 'Подтверждаем…' : 'Одобрить'}
                        </button>
                        <button className={styles.btnReject} onClick={() => setAction('reject')}>Отклонить</button>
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

export function OrganizerRequestsList() {
  const [tab, setTab] = useState('pending')
  const [removed, setRemoved] = useState(() => new Set())
  const [pulse, setPulse] = useState(null)   // { type, key }
  const [pulseX, setPulseX] = useState(0)
  const tabsWrapRef = useRef(null)

  const { items: requests, loading, error, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    ({ limit, offset }) => getOrganizerRequests({ status: tab, limit, offset }),
    [tab],
  )

  useEffect(() => { setRemoved(new Set()) }, [tab])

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
            className={`${styles.floatPlus} ${pulse.type === 'approved' ? styles.floatPlusApproved : styles.floatPlusRejected}`}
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
              <RequestCard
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
