/** Форма смены пароля по ссылке из письма. */
import { useState } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { resetPassword } from '../../../../entities/user/api/auth'
import styles from '../../../../shared/ui/AuthForm/AuthForm.module.css'

export function ResetPasswordForm() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const token = searchParams.get('token') ?? ''

  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    if (password !== confirm) { setError('Пароли не совпадают'); return }
    setLoading(true)
    setError(null)
    try {
      await resetPassword({ token, new_password: password })
      setSuccess(true)
      setTimeout(() => navigate('/auth/login'), 2500)
    } catch (err) {
      setError(err.message || 'Ссылка недействительна или истекла')
    } finally {
      setLoading(false)
    }
  }

  if (!token) {
    return (
      <>
        <div className={styles.title}>Неверная ссылка</div>
        <p style={{ color: 'var(--text-muted)', marginTop: 8 }}>
          Ссылка для смены пароля недействительна или истекла.
        </p>
      </>
    )
  }

  return (
    <>
      <div className={styles.title}>Новый пароль</div>
      <p style={{ color: 'var(--text-muted)', fontSize: 14, marginTop: 4, marginBottom: 8 }}>
        Придумайте новый пароль для вашего аккаунта
      </p>

      {success ? (
        <div className={styles.success}>
          Пароль успешно изменён! Перенаправляем на страницу входа…
        </div>
      ) : (
        <form className={styles.form} onSubmit={handleSubmit} noValidate>
          <div className={styles.group}>
            <label className={styles.label}>Новый пароль</label>
            <input
              type="password"
              placeholder="Минимум 8 символов"
              value={password}
              onChange={e => setPassword(e.target.value)}
              required
              autoFocus
            />
          </div>

          <div className={styles.group}>
            <label className={styles.label}>Повторите пароль</label>
            <input
              type="password"
              placeholder="Введите пароль ещё раз"
              value={confirm}
              onChange={e => setConfirm(e.target.value)}
              required
            />
          </div>

          {error && <div className={styles.error}>{error}</div>}

          <button className={styles.submit} type="submit" disabled={loading || !password || !confirm}>
            {loading ? 'Сохраняем…' : 'Сохранить'}
          </button>
        </form>
      )}
    </>
  )
}
