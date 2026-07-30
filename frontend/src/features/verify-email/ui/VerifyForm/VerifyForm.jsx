/** Форма подтверждения email-кода после регистрации. */
import { useState, useEffect } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { verifyCode, resendCode } from '../../../../entities/user/api/auth'
import styles from '../../../../shared/ui/AuthForm/AuthForm.module.css'

const RESEND_COOLDOWN = 60

export function VerifyForm() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const email = searchParams.get('email') || ''

  const [code, setCode] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [cooldown, setCooldown] = useState(0)

  useEffect(() => {
    if (cooldown <= 0) return
    const timer = setTimeout(() => setCooldown(c => c - 1), 1000)
    return () => clearTimeout(timer)
  }, [cooldown])

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      await verifyCode({ email, code })
      navigate('/auth/login', { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleResend() {
    try {
      await resendCode({ email })
      setCooldown(RESEND_COOLDOWN)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <div className={styles.title}>Подтверди email</div>
      <div style={{ fontSize: 14, color: 'var(--text-muted)', marginTop: 4 }}>
        Мы отправили код на <strong style={{ color: 'var(--text)' }}>{email}</strong>
      </div>

      {error && <div className={styles.error}>{error}</div>}

      <form className={styles.form} onSubmit={handleSubmit}>
        <div className={styles.group}>
          <label className={styles.label}>Код из письма</label>
          <input
            type="text"
            value={code}
            onChange={e => setCode(e.target.value.trim())}
            placeholder="Введи код"
            required
            autoFocus
            inputMode="numeric"
          />
        </div>

        <button className={styles.submit} type="submit" disabled={loading || !code}>
          {loading ? 'Проверяем…' : 'Подтвердить'}
        </button>
      </form>

      <Link to="/auth/register" className={styles.backBtn}>К регистрации</Link>

      <div className={styles.codeHint}>
        <span>Не получил письмо?</span>
        <button className={styles.resendBtn} onClick={handleResend} disabled={cooldown > 0}>
          {cooldown > 0 ? `Отправить повторно (${cooldown}с)` : 'Отправить повторно'}
        </button>
      </div>
    </>
  )
}
