/** Виджет кэшбэка в шапке: пилюля с балансом ShowCash + дропдаун с историей операций. */
import { useState, useEffect, useRef, useCallback } from 'react'
import { useClickOutside } from '../../../../shared/lib/hooks/useClickOutside'
import { RiGiftLine, RiRefreshLine } from 'react-icons/ri'
import { getMe } from '../../../../entities/user/api/user'
import { getTransactions } from '../../../../entities/wallet/api/user'
import { formatDateTimeShort } from '../../../../shared/lib/dateUtils'
import { Skeleton } from '../../../../shared/ui/Skeleton'
import styles from './WalletWidget.module.css'

function formatAmount(n) {
  if (n === null || n === undefined) return '—'
  return parseFloat(n).toLocaleString('ru-RU')
}

/** Подпись операции. Кэшбэк: credit — начисление, debit — списание. */
function txLabel(tx) {
  if (tx.type === 'purchase') return 'Покупка билета'
  if (tx.type === 'cashback') {
    return tx.direction === 'credit' ? 'Начисление кэшбэка' : 'Списание кэшбэка'
  }
  if (tx.type === 'refund') return 'Возврат средств'
  return tx.description
}

/** Покупка «деньги + кэшбэк» — две транзакции с общим reference_id.
 *  Склеиваем их в одну строку: сумма покупки + сколько списано кэшбэком. */
function groupTransactions(txs) {
  const purchaseByRef = new Map()
  txs.forEach(t => {
    if (t.type === 'purchase' && t.reference_id) purchaseByRef.set(t.reference_id, t)
  })
  const isMergedCashback = t =>
    t.type === 'cashback' && t.direction === 'debit' &&
    t.reference_id && purchaseByRef.has(t.reference_id)

  return txs
    .filter(t => !isMergedCashback(t))
    .map(t => {
      if (t.type !== 'purchase' || !t.reference_id) return t
      const cb = txs.find(x => x !== t && isMergedCashback(x) && x.reference_id === t.reference_id)
      return cb ? { ...t, cashbackSpent: cb.amount } : t
    })
}

export function WalletWidget() {
  const [wallet, setWallet] = useState(null)
  const [transactions, setTransactions] = useState(null)
  const [open, setOpen] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const ref = useRef(null)

  const load = useCallback(async (silent = false) => {
    if (silent) setRefreshing(true)
    try {
      const [me, txs] = await Promise.all([
        getMe(),
        getTransactions({ limit: 20 }).catch(() => []),
      ])
      setWallet(me)
      // Внутренней валюты нет — показываем только операции кэшбэка и покупки
      setTransactions(groupTransactions((Array.isArray(txs) ? txs : []).filter(t => t.type !== 'topup')))
    } catch {
      // не критично
    } finally {
      setRefreshing(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  useClickOutside(ref, useCallback(() => setOpen(false), []))

  const cashback = parseFloat(wallet?.showcash_balance ?? 0)

  return (
    <div className={styles.widget} ref={ref}>
      <button
        className={`${styles.pill}${open ? ' ' + styles.pillOpen : ''}`}
        onClick={() => setOpen(v => !v)}
        aria-label="Кэшбэк"
      >
        <RiGiftLine className={styles.pillIcon} />
        <span className={styles.pillAmount}>
          {wallet ? formatAmount(cashback) : <Skeleton width={34} height={13} radius={5} />}
        </span>
        <span className={styles.pillCurrency}>SC</span>
      </button>

      {open && (
        <div className={styles.dropdown} role="dialog" aria-label="Кэшбэк">
          <div className={styles.ddHead}>
            <span className={styles.ddTitle}>Кэшбэк</span>
            <button
              className={`${styles.ddRefresh}${refreshing ? ' ' + styles.ddRefreshSpin : ''}`}
              onClick={e => { e.stopPropagation(); load(true) }}
              aria-label="Обновить"
            >
              <RiRefreshLine />
            </button>
          </div>

          <div className={styles.ddTotal}>
            <span className={styles.ddTotalLabel}>ShowCash</span>
            <span className={styles.ddTotalValue}>{formatAmount(cashback)} SC</span>
          </div>

          <div className={styles.ddHistoryLabel}>История операций</div>

          {transactions === null && (
            <div className={styles.ddEmpty}>Загрузка…</div>
          )}

          {transactions !== null && transactions.length === 0 && (
            <div className={styles.ddEmpty}>Операций пока нет</div>
          )}

          {transactions !== null && transactions.length > 0 && (
            <div className={styles.ddHistory}>
              {transactions.map(tx => {
                const isCredit = tx.direction === 'credit'
                return (
                  <div key={tx.id} className={styles.txRow}>
                    <div className={styles.txInfo}>
                      <span className={styles.txLabel}>{txLabel(tx)}</span>
                      <span className={styles.txDate}>{formatDateTimeShort(tx.created_at)}</span>
                    </div>
                    <div className={styles.txAmounts}>
                      <span className={`${styles.txAmount} ${isCredit ? styles.txCredit : styles.txDebit}`}>
                        {isCredit ? '+' : '−'}{formatAmount(tx.amount)}
                      </span>
                      {tx.cashbackSpent != null && (
                        <span className={styles.txCashbackPart}>
                          −{formatAmount(tx.cashbackSpent)} SC
                        </span>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
