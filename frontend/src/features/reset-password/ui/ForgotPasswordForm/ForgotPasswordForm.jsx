/** Форма запроса письма для сброса пароля. */
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { forgotPassword } from '../../../../entities/user/api/auth'
import styles from '../../../../shared/ui/AuthForm/AuthForm.module.css'

export function ForgotPasswordForm() {
  const [email, setEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [sent, setSent] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      await forgotPassword(email)
      setSent(true)
    } catch (err) {
      setError(err.message || 'Ошибка при отправке письма')
    } finally {
      setLoading(false)
    }
  }

  if (sent) {
    return (
      <>
        <div className={styles.title}>Сброс пароля</div>
        <div className={styles.success}>
          Письмо отправлено! Проверьте почту и перейдите по ссылке для смены пароля.
        </div>
        <Link to="/auth/login" style={{ display: 'block', marginTop: 16, fontSize: 14, color: 'var(--accent)' }}>
          Вернуться на вход
        </Link>
      </>
    )
  }

  return (
    <>
      <div className={styles.title}>Сброс пароля</div>
      <p style={{ color: 'var(--text-muted)', fontSize: 14, marginTop: 4, marginBottom: 8 }}>
        Укажите email — мы отправим ссылку для смены пароля
      </p>

      {error && <div className={styles.error}>{error}</div>}

      <form className={styles.form} onSubmit={handleSubmit} noValidate>
        <div className={styles.group}>
          <label className={styles.label}>Email</label>
          <input
            type="email"
            placeholder="your@email.com"
            value={email}
            onChange={e => setEmail(e.target.value)}
            required
            autoFocus
          />
        </div>

        <button className={styles.submit} type="submit" disabled={loading || !email}>
          {loading ? 'Отправляем…' : 'Отправить письмо'}
        </button>
      </form>

      <Link to="/auth/login" style={{ display: 'block', marginTop: 12, fontSize: 13, color: 'var(--accent)' }}>
        Вернуться на вход
      </Link>
    </>
  )
}
