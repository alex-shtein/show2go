/** Форма входа по email и паролю. */
import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { login as apiLogin } from '../../../../entities/user/api/auth'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { PasswordInput } from '../../../../shared/ui/PasswordInput'
import styles from '../../../../shared/ui/AuthForm/AuthForm.module.css'

export function LoginForm() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const returnTo = searchParams.get('returnTo') || '/events'

  const [form, setForm] = useState({ email: '', password: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  function handleChange(e) {
    setForm(prev => ({ ...prev, [e.target.name]: e.target.value }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const tokens = await apiLogin({ email: form.email, password: form.password })
      login(tokens)
      navigate(returnTo, { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <div className={styles.title}>Войти в Show2Go</div>

      {error && <div className={styles.error}>{error}</div>}

      <form className={styles.form} onSubmit={handleSubmit} noValidate>
        <div className={styles.group}>
          <label className={styles.label}>Email</label>
          <input
            type="email"
            name="email"
            value={form.email}
            onChange={handleChange}
            placeholder="your@email.com"
            required
            autoFocus
          />
        </div>

        <div className={styles.group}>
          <label className={styles.label}>Пароль</label>
          <PasswordInput
            name="password"
            value={form.password}
            onChange={handleChange}
            placeholder="••••••••"
            required
          />
        </div>

        <div style={{ textAlign: 'right', marginTop: '-4px' }}>
          <Link to="/auth/forgot-password" style={{ fontSize: '13px', color: 'var(--accent)' }}>
            Забыли пароль?
          </Link>
        </div>

        <button className={styles.submit} type="submit" disabled={loading}>
          {loading ? 'Входим…' : 'Войти'}
        </button>
      </form>

      <div className={styles.footer}>
        Нет аккаунта?{' '}
        <Link to="/auth/register">Зарегистрироваться</Link>
      </div>
    </>
  )
}
