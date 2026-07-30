/** Модалка оплаты билета: сводка по тарифу, опциональное списание ShowCash,
 *  кнопка оплаты. Рубли — уход на форму банка; покрыто ShowCash — билет сразу. */
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Modal, ModalCard } from '../../../../shared/ui/Modal'
import { purchaseTicket } from '../../../../entities/ticket/api/user'
import { getMe } from '../../../../entities/user/api/user'
import { formatTicketPrice } from '../../../../shared/lib/dateUtils'
import styles from './PurchaseModal.module.css'

export function PurchaseModal({ eventId, tier, tierName, onBack, onClose, onSuccess }) {
  const navigate = useNavigate()
  const [balance, setBalance] = useState(null)
  const [useShowcash, setUseShowcash] = useState(false)
  const [purchasing, setPurchasing] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    getMe()
      .then(w => setBalance(Number(w?.showcash_balance ?? 0)))
      .catch(() => setBalance(0))
  }, [])

  const price = Number(tier?.price ?? 0)
  const isFree = price === 0
  const cashback = balance ?? 0
  const showcashApplied = useShowcash ? Math.min(cashback, price) : 0
  const rubToPay = price - showcashApplied

  async function handlePay() {
    setPurchasing(true)
    setError(null)
    try {
      const result = await purchaseTicket({ eventId, tierId: tier.id, useShowcash })
      if (result.status === 'pending' && result.payment_url) {
        window.location.href = result.payment_url   // форма банка
        return
      }
      onSuccess?.()                                  // покрыто ShowCash / бесплатно
      onClose?.()
      setTimeout(() => navigate('/tickets'), 1500)
    } catch (err) {
      setError(err.message || 'Ошибка при покупке')
      setPurchasing(false)
    }
  }

  const payLabel = purchasing
    ? (isFree ? 'Регистрация…' : 'Оплата…')
    : isFree ? 'Зарегистрироваться'
      : rubToPay > 0 ? `Оплатить ${formatTicketPrice(rubToPay)}` : 'Получить билет'

  return (
    <Modal onClose={onClose}>
      <ModalCard title={isFree ? 'Регистрация' : 'Оплата'} onClose={onClose}>
        <div className={styles.body}>
          <div className={styles.summary}>
            {tierName && <span className={styles.tierTag}>{tierName}</span>}
            <div className={styles.summaryRow}>
              <span>Стоимость билета</span>
              <b>{formatTicketPrice(price)}</b>
            </div>
          </div>

          {balance === null ? (
            <div className={styles.muted}>Загружаем баланс…</div>
          ) : cashback > 0 && price > 0 ? (
            <label className={`${styles.showcash}${useShowcash ? ` ${styles.showcashOn}` : ''}`}>
              <input
                type="checkbox"
                checked={useShowcash}
                onChange={e => setUseShowcash(e.target.checked)}
              />
              <span className={styles.showcashInfo}>
                <span className={styles.showcashTitle}>Списать ShowCash</span>
                <span className={styles.showcashNote}>
                  Баланс: {cashback.toLocaleString('ru-RU')} SC
                  {showcashApplied > 0 && ` · применится ${showcashApplied.toLocaleString('ru-RU')} SC`}
                </span>
              </span>
            </label>
          ) : null}

          {!isFree && (
            <div className={styles.total}>
              <span>{showcashApplied > 0 ? 'К оплате картой' : 'К оплате'}</span>
              <span className={styles.totalValue}>{formatTicketPrice(rubToPay)}</span>
            </div>
          )}

          {error && <div className={styles.error}>{error}</div>}

          <div className={styles.actions}>
            {onBack && (
              <button type="button" className={styles.btnSecondary} onClick={onBack} disabled={purchasing}>
                Назад
              </button>
            )}
            <button
              type="button"
              className={styles.btnPay}
              onClick={handlePay}
              disabled={purchasing || balance === null}
            >
              {payLabel}
            </button>
          </div>
        </div>
      </ModalCard>
    </Modal>
  )
}
