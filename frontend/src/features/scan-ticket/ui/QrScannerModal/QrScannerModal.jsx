/** Модальное окно с камерой для сканирования QR-кодов билетов. */
import { useEffect, useRef, useState } from 'react'
import { Html5Qrcode } from 'html5-qrcode'
import { scanTicket } from '../../../../entities/ticket/api/admin'
import { formatDateShort } from '../../../../shared/lib/dateUtils'
import { Modal } from '../../../../shared/ui/Modal'
import styles from './QrScannerModal.module.css'

function CheckIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  )
}

export function QrScannerModal({ event, onClose }) {
  const scannerRef = useRef(null)
  const scanningGuard = useRef(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [cameraError, setCameraError] = useState(null)

  async function startScanner() {
    if (scannerRef.current) return
    const html5QrCode = new Html5Qrcode('qr-reader')
    scannerRef.current = html5QrCode
    try {
      const boxSize = Math.round(Math.min(window.innerWidth, window.innerHeight) * 0.7)
      await html5QrCode.start(
        { facingMode: 'environment' },
        { fps: 10, qrbox: { width: boxSize, height: boxSize } },
        async (decodedText) => {
          if (scanningGuard.current) return
          scanningGuard.current = true
          try {
            const ticket = await scanTicket(decodedText, event.id)
            await html5QrCode.stop()
            setResult(ticket)
          } catch (err) {
            scanningGuard.current = false
            setError(err.message || 'Ошибка сканирования')
            setTimeout(() => setError(null), 3000)
          }
        },
      )
    } catch {
      scannerRef.current = null
      setCameraError('Нет доступа к камере. Разрешите использование в настройках браузера.')
    }
  }

  async function stopScanner() {
    const scanner = scannerRef.current
    if (!scanner) return
    scannerRef.current = null
    try { await scanner.stop() } catch {}
    try { scanner.clear() } catch {}
  }

  useEffect(() => {
    const timer = setTimeout(() => { startScanner() }, 0)
    return () => { clearTimeout(timer); stopScanner() }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  async function handleNext() {
    await stopScanner()
    setResult(null)
    scanningGuard.current = false
    setTimeout(() => { startScanner() }, 150)
  }

  return (
    <Modal onClose={onClose}>
      <div className={styles.modal}>
        <div className={styles.scannerHeader}>
          <button className={styles.back} onClick={onClose}>← Назад</button>
          <div className={styles.eventName}>{event.title}</div>
        </div>

        {cameraError ? (
          <div className={styles.cameraError}>{cameraError}</div>
        ) : result ? (
          <div className={styles.result}>
            <div className={styles.resultIcon}><CheckIcon /></div>
            <div className={styles.resultOk}>Аутентификация успешна</div>
            <div className={styles.resultCard}>
              <div className={styles.resultRow}>
                <span className={styles.resultLabel}>Мероприятие</span>
                <span className={styles.resultValue}>{event.title}</span>
              </div>
              <div className={styles.resultRow}>
                <span className={styles.resultLabel}>Билет</span>
                <span className={`${styles.resultValue} ${styles.resultValueMono}`}>#{result.id.slice(0, 8).toUpperCase()}</span>
              </div>
              {result.tier_name && (
                <div className={styles.resultRow}>
                  <span className={styles.resultLabel}>Тариф</span>
                  <span className={styles.resultValue}>{result.tier_name}</span>
                </div>
              )}
              {result.buyer_first_name && (
                <div className={styles.resultRow}>
                  <span className={styles.resultLabel}>Покупатель</span>
                  <span className={styles.resultValue}>
                    {result.buyer_first_name} {result.buyer_last_name}
                    {result.buyer_username
                      ? <span style={{ color: 'rgba(255,255,255,0.45)', fontWeight: 400 }}> @{result.buyer_username}</span>
                      : null}
                  </span>
                </div>
              )}
              <div className={styles.resultRow}>
                <span className={styles.resultLabel}>Куплен</span>
                <span className={styles.resultValue}>{formatDateShort(result.created_at)}</span>
              </div>
            </div>
            <div className={styles.resultActions}>
              <button className={`${styles.btn} ${styles.btnNext}`} onClick={handleNext}>Следующий билет</button>
              <button className={`${styles.btn} ${styles.btnClose}`} onClick={onClose}>Закрыть</button>
            </div>
          </div>
        ) : (
          <div className={styles.body}>
            <div className={styles.viewfinder}>
              <div id="qr-reader" className={styles.reader} />
              <div className={styles.corners}>
                <div className={styles.cornerBr} />
                <div className={styles.cornerBl} />
              </div>
            </div>
            {error && <div className={styles.error}>{error}</div>}
            <div className={styles.hint}>Наведите камеру на QR-код билета</div>
          </div>
        )}
      </div>
    </Modal>
  )
}
