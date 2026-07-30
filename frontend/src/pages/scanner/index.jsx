/** Публичная страница делегированного сканера — без авторизации. */
import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { Html5Qrcode } from 'html5-qrcode'
import { activateScannerLink, scanWithSession } from '../../entities/ticket/api/scanner'
import { formatDateShort } from '../../shared/lib/dateUtils'
import styles from './ScannerPage.module.css'

function CheckIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  )
}

function QrIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
      <path d="M14 14h2v2h-2zM18 14h3v3h-3zM14 18h3v3h-3z" />
    </svg>
  )
}

export function ScannerPage() {
  const { token } = useParams()

  const [status, setStatus] = useState('activating') // activating | ready | expired | notfound | cameradeny
  const [result, setResult] = useState(null)
  const [scanError, setScanError] = useState(null)

  const scannerRef = useRef(null)
  const scanningGuard = useRef(false)
  const autoNextTimer = useRef(null)

  useEffect(() => {
    activateScannerLink(token)
      .then(() => setStatus('ready'))
      .catch((err) => {
        if (err.status === 404) setStatus('notfound')
        else setStatus('expired')
      })
  }, [token])

  useEffect(() => {
    if (status === 'ready') startScanner()
    return () => { stopScanner(); clearTimeout(autoNextTimer.current) }
  }, [status]) // eslint-disable-line react-hooks/exhaustive-deps

  async function startScanner() {
    if (scannerRef.current) return
    const html5QrCode = new Html5Qrcode('qr-reader-public')
    scannerRef.current = html5QrCode
    try {
      const boxSize = Math.round(Math.min(window.innerWidth, window.innerHeight) * 0.72)
      await html5QrCode.start(
        { facingMode: 'environment' },
        { fps: 10, qrbox: { width: boxSize, height: boxSize } },
        async (decodedText) => {
          if (scanningGuard.current) return
          scanningGuard.current = true
          try {
            const ticket = await scanWithSession(token, decodedText)
            await stopScanner()
            setResult(ticket)
            autoNextTimer.current = setTimeout(() => handleNext(), 2500)
          } catch (err) {
            scanningGuard.current = false
            setScanError(err.message || 'Ошибка сканирования')
            setTimeout(() => setScanError(null), 3000)
          }
        },
      )
    } catch {
      scannerRef.current = null
      setStatus('cameradeny')
    }
  }

  async function stopScanner() {
    const scanner = scannerRef.current
    if (!scanner) return
    scannerRef.current = null
    try { await scanner.stop() } catch {}
    try { scanner.clear() } catch {}
  }

  async function handleNext() {
    clearTimeout(autoNextTimer.current)
    await stopScanner()
    setResult(null)
    scanningGuard.current = false
    setTimeout(() => startScanner(), 150)
  }

  if (status === 'activating') {
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <div className={styles.center}>
            <div className={styles.spinner} />
            <div className={styles.hint}>Открываем сессию…</div>
          </div>
        </div>
      </div>
    )
  }

  if (status === 'notfound') {
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <div className={styles.center}>
            <div className={styles.errorTitle}>Ссылка не найдена</div>
            <div className={styles.hint}>Проверьте правильность ссылки</div>
          </div>
        </div>
      </div>
    )
  }

  if (status === 'expired') {
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <div className={styles.center}>
            <div className={styles.errorTitle}>Сессия истекла</div>
            <div className={styles.hint}>Попросите организатора открыть ссылку заново</div>
          </div>
        </div>
      </div>
    )
  }

  if (status === 'cameradeny') {
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <div className={styles.header}>
            <QrIcon />
            <div className={styles.eventName}>Сканер билетов</div>
          </div>
          <div className={styles.center}>
            <div className={styles.errorTitle}>Нет доступа к камере</div>
            <div className={styles.hint}>Разрешите использование камеры в настройках браузера</div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className={styles.page}>
      <div className={styles.card}>
        <div className={styles.header}>
          <QrIcon />
          <div className={styles.eventName}>Сканер билетов</div>
        </div>

        {result ? (
          <div className={styles.result}>
            <div className={styles.resultIcon}><CheckIcon /></div>
            <div className={styles.resultOk}>Аутентификация успешна</div>
            <div className={styles.resultCard}>
              <div className={styles.resultRow}>
                <span className={styles.resultLabel}>Билет</span>
                <span className={`${styles.resultValue} ${styles.resultValueMono}`}>
                  #{result.id.slice(0, 8).toUpperCase()}
                </span>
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
                      ? <span className={styles.username}> @{result.buyer_username}</span>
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
              <button className={`${styles.btn} ${styles.btnNext}`} onClick={handleNext}>
                Следующий билет
              </button>
            </div>
          </div>
        ) : (
          <div className={styles.body}>
            <div className={styles.viewfinder}>
              <div id="qr-reader-public" className={styles.reader} />
              <div className={styles.corners}>
                <div className={styles.cornerBr} />
                <div className={styles.cornerBl} />
              </div>
            </div>
            {scanError && <div className={styles.scanError}>{scanError}</div>}
            <div className={styles.hint}>Наведите камеру на QR-код билета</div>
          </div>
        )}
      </div>
    </div>
  )
}
