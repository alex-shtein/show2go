/** Модальное окно подтверждения действия.
 *  Рендерится порталом в body — чтобы оверлей всегда покрывал весь экран
 *  (иначе внутри трансформированных предков, напр. flip-карточки билета,
 *  position:fixed считается от предка, а не от окна).
 *
 *  onConfirm — async, может бросить исключение. Модалка сама awaits его и
 *  показывает busy. Если заданы successTitle/successText — после успеха
 *  показывает успех-экран и закрывается сама; иначе закрытие — на onConfirm. */
import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { RiCheckLine } from 'react-icons/ri'
import styles from './ConfirmModal.module.css'

export function ConfirmModal({
  title,
  text,
  confirmLabel = 'Подтвердить',
  cancelLabel = 'Отмена',
  danger = false,
  successTitle,
  successText,
  onConfirm,
  onCancel,
  children,
  confirmDisabled = false,
}) {
  const [phase, setPhase] = useState('idle')   // idle | busy | success
  const [err, setErr] = useState(null)

  // Esc — отмена (только в idle); блокируем скролл фона, пока открыто
  useEffect(() => {
    function onKey(e) {
      if (e.key === 'Escape' && phase === 'idle') onCancel?.()
    }
    document.addEventListener('keydown', onKey)
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = prevOverflow
    }
  }, [onCancel, phase])

  // авто-закрытие после успеха
  useEffect(() => {
    if (phase !== 'success') return
    const t = setTimeout(() => onCancel?.(), 1400)
    return () => clearTimeout(t)
  }, [phase, onCancel])

  async function handleConfirm() {
    setPhase('busy')
    setErr(null)
    try {
      await onConfirm?.()
      if (successTitle) setPhase('success')
      // без успех-экрана закрытие выполняет сам onConfirm (напр. выход из аккаунта)
    } catch (e) {
      setErr(e?.message || 'Ошибка')
      setPhase('idle')
    }
  }

  const busy = phase === 'busy'

  return createPortal(
    <div className={styles.overlay} onClick={phase === 'idle' ? onCancel : undefined}>
      <div className={styles.dialog} role="dialog" aria-modal="true" onClick={e => e.stopPropagation()}>
        {phase === 'success' ? (
          <div className={styles.success}>
            <span className={styles.successIcon}><RiCheckLine /></span>
            <div className={styles.title}>{successTitle}</div>
            {successText && <div className={styles.text}>{successText}</div>}
          </div>
        ) : (
          <>
            <div className={styles.title}>{title}</div>
            {text && <div className={styles.text}>{text}</div>}
            {children}
            {err && <div className={styles.errorLine}>{err}</div>}
            <div className={styles.actions}>
              <button className={`${styles.btn} ${styles.btnCancel}`} onClick={onCancel} disabled={busy}>
                {cancelLabel}
              </button>
              <button
                className={`${styles.btn} ${styles.btnConfirm}${danger ? ' ' + styles.btnConfirmDanger : ''}`}
                onClick={handleConfirm}
                disabled={busy || confirmDisabled}
              >
                {busy ? '…' : confirmLabel}
              </button>
            </div>
          </>
        )}
      </div>
    </div>,
    document.body,
  )
}
