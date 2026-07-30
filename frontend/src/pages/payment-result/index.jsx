/** Страница возврата с платёжной формы банка: опрашивает статус заказа. */
import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { RiCheckboxCircleLine, RiCloseCircleLine, RiTimeLine, RiLoader4Line } from 'react-icons/ri'
import { Header } from '../../widgets/header'
import { getPurchaseOrder } from '../../entities/ticket/api/user'
import styles from './PaymentResult.module.css'

const POLL_INTERVAL_MS = 2500
const MAX_POLLS = 24 // ~1 минута, дальше — кнопка ручной проверки

export function PaymentResultPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const orderId = params.get('order_id')
  const [state, setState] = useState({ status: orderId ? 'polling' : 'error', error: null })
  const pollCount = useRef(0)
  const timerRef = useRef(null)

  async function checkOnce() {
    try {
      const result = await getPurchaseOrder(orderId)
      if (result.status === 'completed') {
        setState({ status: 'completed', error: null })
        setTimeout(() => navigate('/tickets'), 2000)
        return true
      }
      if (result.status === 'failed' || result.status === 'expired') {
        setState({ status: result.status, error: null })
        return true
      }
      return false
    } catch (err) {
      setState({ status: 'error', error: err.message || 'Не удалось проверить оплату' })
      return true
    }
  }

  useEffect(() => {
    if (!orderId) return
    let stopped = false
    async function loop() {
      const done = await checkOnce()
      if (stopped || done) return
      pollCount.current += 1
      if (pollCount.current >= MAX_POLLS) {
        setState({ status: 'timeout', error: null })
        return
      }
      timerRef.current = setTimeout(loop, POLL_INTERVAL_MS)
    }
    loop()
    return () => { stopped = true; clearTimeout(timerRef.current) }
  }, [orderId]) // eslint-disable-line react-hooks/exhaustive-deps

  const { status, error } = state

  return (
    <>
      <Header title="Оплата" />
      <div className="app-main-body">
        {status === 'polling' && (
          <div className={styles.box}>
            <RiLoader4Line className={`${styles.icon} ${styles.iconPolling}`} />
            <div className={styles.title}>Проверяем оплату…</div>
            <div className={styles.subtitle}>Обычно это занимает несколько секунд</div>
          </div>
        )}
        {status === 'completed' && (
          <div className={styles.box}>
            <RiCheckboxCircleLine className={`${styles.icon} ${styles.iconSuccess}`} />
            <div className={styles.title}>Оплата прошла!</div>
            <div className={styles.subtitle}>Билет уже в разделе «Билеты» — переходим…</div>
          </div>
        )}
        {(status === 'failed' || status === 'expired') && (
          <div className={styles.box}>
            <RiCloseCircleLine className={`${styles.icon} ${styles.iconDanger}`} />
            <div className={styles.title}>
              {status === 'failed' ? 'Оплата не прошла' : 'Время оплаты истекло'}
            </div>
            <div className={styles.subtitle}>
              Деньги не списаны, применённый ShowCash возвращён. Попробуйте купить билет ещё раз.
            </div>
            <button className={styles.btn} onClick={() => navigate(-1)}>Вернуться к событию</button>
          </div>
        )}
        {status === 'timeout' && (
          <div className={styles.box}>
            <RiTimeLine className={`${styles.icon} ${styles.iconMuted}`} />
            <div className={styles.title}>Ждём подтверждение банка</div>
            <div className={styles.subtitle}>
              Если вы оплатили — билет появится автоматически. Можно проверить вручную.
            </div>
            <button
              className={styles.btn}
              onClick={() => { pollCount.current = 0; setState({ status: 'polling', error: null }); checkOnce() }}
            >
              Проверить ещё раз
            </button>
          </div>
        )}
        {status === 'error' && (
          <div className={styles.box}>
            <RiCloseCircleLine className={`${styles.icon} ${styles.iconDanger}`} />
            <div className={styles.title}>Что-то пошло не так</div>
            <div className={styles.subtitle}>{error || 'Заказ не найден'}</div>
            <button className={styles.btn} onClick={() => navigate('/tickets')}>Мои билеты</button>
          </div>
        )}
      </div>
    </>
  )
}
