/** Кнопки одобрения/отклонения события на модерации. */
import { useState } from 'react'
import { RiShieldCheckLine, RiCloseLine, RiEyeLine } from 'react-icons/ri'
import { approveEvent, rejectEvent } from '../../../../entities/event/api/admin'
import styles from './ModerationControls.module.css'

export function ModerationControls({ eventId, onApprove, onReject, onPreview, loading: externalLoading }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const busy = loading || externalLoading

  async function handle(apiFn, callback) {
    setLoading(true)
    setError(null)
    try {
      await apiFn(eventId)
      callback?.(eventId)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className={styles.actions}>
      {onPreview && (
        <button className={`${styles.btn} ${styles.btnPreview}`} onClick={onPreview} disabled={busy}>
          <RiEyeLine /> Предпросмотр
        </button>
      )}
      {error && <div className={styles.cardError}>{error}</div>}
      <div className={styles.actionsRow}>
        <button className={`${styles.btn} ${styles.btnReject}`} onClick={() => handle(rejectEvent, onReject)} disabled={busy}>
          <RiCloseLine /> Отклонить
        </button>
        <button className={`${styles.btn} ${styles.btnApprove}`} onClick={() => handle(approveEvent, onApprove)} disabled={busy}>
          <RiShieldCheckLine /> Одобрить
        </button>
      </div>
    </div>
  )
}
