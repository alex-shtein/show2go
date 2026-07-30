/** Форма регистрации нового аккаунта. */
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { register as apiRegister } from '../../../../entities/user/api/auth'
import { PasswordInput } from '../../../../shared/ui/PasswordInput'
import styles from '../../../../shared/ui/AuthForm/AuthForm.module.css'

function formatBirthDate(raw) {
  const digits = raw.replace(/\D/g, '').slice(0, 8)
  if (digits.length <= 2) return digits
  if (digits.length <= 4) return digits.slice(0, 2) + '.' + digits.slice(2)
  return digits.slice(0, 2) + '.' + digits.slice(2, 4) + '.' + digits.slice(4)
}

export function RegisterForm() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    first_name: '', last_name: '', username: '', email: '',
    gender: '', birth_date: '', password: '', password_confirm: '',
  })
  const [fieldErrors, setFieldErrors] = useState({})
  const [agreedTerms, setAgreedTerms] = useState(false)
  const [agreedPrivacy, setAgreedPrivacy] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  function handleChange(e) {
    const { name, value } = e.target
    setForm(prev => ({ ...prev, [name]: value }))
    if (fieldErrors[name]) setFieldErrors(prev => ({ ...prev, [name]: null }))
  }

  function validate() {
    const errs = {}
    if (!form.first_name.trim())     errs.first_name = 'Введите имя'
    if (!form.last_name.trim())      errs.last_name = 'Введите фамилию'
    if (!form.username.trim())       errs.username = 'Введите имя пользователя'
    if (!form.email.trim())          errs.email = 'Введите email'
    if (!form.gender)                errs.gender = 'Выберите пол'
    if (!form.birth_date) {
      errs.birth_date = 'Укажите дату рождения'
    } else {
      const parts = form.birth_date.split('.')
      const [dd, mm, yyyy] = parts.map(Number)
      const isComplete = form.birth_date.length === 10
      const date = isComplete ? new Date(yyyy, mm - 1, dd) : null
      const isRealDate = date && date.getFullYear() === yyyy && date.getMonth() === mm - 1 && date.getDate() === dd
      if (!isComplete || !isRealDate) errs.birth_date = 'Введите корректную дату'
      else if (yyyy < new Date().getFullYear() - 120) errs.birth_date = 'Слишком давняя дата'
      else if (date >= new Date()) errs.birth_date = 'Дата должна быть в прошлом'
    }
    if (!form.password)              errs.password = 'Введите пароль'
    if (form.password !== form.password_confirm) errs.password_confirm = 'Пароли не совпадают'
    return errs
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const errs = validate()
    if (Object.keys(errs).length) { setFieldErrors(errs); return }
    setLoading(true)
    setError(null)
    try {
      const [dd, mm, yyyy] = form.birth_date.split('.')
      await apiRegister({ ...form, birth_date: `${yyyy}-${mm}-${dd}`, accepted_terms: agreedTerms, accepted_privacy: agreedPrivacy })
      navigate(`/auth/verify?email=${encodeURIComponent(form.email)}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <div className={styles.title}>Создать аккаунт</div>

      {error && <div className={styles.error}>{error}</div>}

      <form className={styles.form} onSubmit={handleSubmit} noValidate>
        <div className={styles.row}>
          <div className={styles.group}>
            <label className={styles.label}>Имя</label>
            <input type="text" name="first_name" value={form.first_name} onChange={handleChange}
              placeholder="Иван" className={fieldErrors.first_name ? styles.inputError : ''} />
            {fieldErrors.first_name && <div className={styles.fieldError}>{fieldErrors.first_name}</div>}
          </div>
          <div className={styles.group}>
            <label className={styles.label}>Фамилия</label>
            <input type="text" name="last_name" value={form.last_name} onChange={handleChange}
              placeholder="Иванов" className={fieldErrors.last_name ? styles.inputError : ''} />
            {fieldErrors.last_name && <div className={styles.fieldError}>{fieldErrors.last_name}</div>}
          </div>
        </div>

        <div className={styles.group}>
          <label className={styles.label}>Имя пользователя</label>
          <input type="text" name="username" value={form.username} onChange={handleChange}
            placeholder="ivan_ivanov" className={fieldErrors.username ? styles.inputError : ''} />
          {fieldErrors.username && <div className={styles.fieldError}>{fieldErrors.username}</div>}
        </div>

        <div className={styles.group}>
          <label className={styles.label}>Email</label>
          <input type="email" name="email" value={form.email} onChange={handleChange}
            placeholder="your@email.com" className={fieldErrors.email ? styles.inputError : ''} />
          {fieldErrors.email && <div className={styles.fieldError}>{fieldErrors.email}</div>}
        </div>

        <div className={styles.row}>
          <div className={styles.group}>
            <label className={styles.label}>Пол</label>
            <div className={styles.radioGroup}>
              <label className={styles.radioLabel}>
                <input type="radio" name="gender" value="m" checked={form.gender === 'm'} onChange={handleChange} />
                Мужской
              </label>
              <label className={styles.radioLabel}>
                <input type="radio" name="gender" value="w" checked={form.gender === 'w'} onChange={handleChange} />
                Женский
              </label>
            </div>
            {fieldErrors.gender && <div className={styles.fieldError}>{fieldErrors.gender}</div>}
          </div>

          <div className={styles.group}>
            <label className={styles.label}>Дата рождения</label>
            <input
              type="text" inputMode="numeric" placeholder="ДД.ММ.ГГГГ"
              value={form.birth_date} maxLength={10}
              onChange={e => {
                const val = formatBirthDate(e.target.value)
                setForm(prev => ({ ...prev, birth_date: val }))
                if (fieldErrors.birth_date) setFieldErrors(prev => ({ ...prev, birth_date: null }))
              }}
              style={fieldErrors.birth_date ? { borderColor: 'var(--danger, #f4212e)' } : {}}
            />
            {fieldErrors.birth_date && <div className={styles.fieldError}>{fieldErrors.birth_date}</div>}
          </div>
        </div>

        <div className={styles.group}>
          <label className={styles.label}>Пароль</label>
          <PasswordInput
            name="password"
            value={form.password}
            onChange={handleChange}
            placeholder="Минимум 8 символов"
            className={fieldErrors.password ? styles.inputError : ''}
          />
          {fieldErrors.password && <div className={styles.fieldError}>{fieldErrors.password}</div>}
        </div>

        <div className={styles.group}>
          <label className={styles.label}>Повторите пароль</label>
          <PasswordInput
            name="password_confirm"
            value={form.password_confirm}
            onChange={handleChange}
            placeholder="Введите пароль ещё раз"
            className={fieldErrors.password_confirm ? styles.inputError : ''}
          />
          {fieldErrors.password_confirm && <div className={styles.fieldError}>{fieldErrors.password_confirm}</div>}
        </div>

        <label className={styles.consent}>
          <input type="checkbox" checked={agreedTerms} onChange={e => setAgreedTerms(e.target.checked)} />
          <span>
            Я принимаю{' '}
            <a
              href="/user-agreement"
              target="_blank"
              rel="noopener noreferrer"
              className={styles.consentLink}
              onClick={e => e.stopPropagation()}
            >
              Пользовательское соглашение
            </a>
          </span>
        </label>

        <label className={styles.consent}>
          <input type="checkbox" checked={agreedPrivacy} onChange={e => setAgreedPrivacy(e.target.checked)} />
          <span>
            Я принимаю{' '}
            <a
              href="/privacy-policy"
              target="_blank"
              rel="noopener noreferrer"
              className={styles.consentLink}
              onClick={e => e.stopPropagation()}
            >
              Политику конфиденциальности
            </a>
          </span>
        </label>

        <button className={styles.submit} type="submit" disabled={loading || !agreedTerms || !agreedPrivacy}>
          {loading ? 'Регистрируемся…' : 'Зарегистрироваться'}
        </button>
      </form>

      <div className={styles.footer}>
        Уже есть аккаунт? <Link to="/auth/login">Войти</Link>
      </div>
    </>
  )
}
