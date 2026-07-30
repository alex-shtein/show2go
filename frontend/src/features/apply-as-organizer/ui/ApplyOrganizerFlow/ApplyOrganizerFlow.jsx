/** Флоу подачи заявки на статус организатора. */
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { createOrganizerRequest, getMyOrganizerRequests } from '../../../../entities/organizer/api/user'
import { useAuth } from '../../../../entities/user/model/auth-context'
import styles from './ApplyOrganizerFlow.module.css'


function OrganizerIllustration() {
  return (
    <svg viewBox="0 0 280 220" fill="none" xmlns="http://www.w3.org/2000/svg"
      style={{ width: '100%', maxWidth: '300px', overflow: 'visible', display: 'block' }}>
      <defs>
        <linearGradient id="bg1" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#aa3bff" /><stop offset="100%" stopColor="#c084fc" />
        </linearGradient>
        <linearGradient id="bg2" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#3b82f6" /><stop offset="100%" stopColor="#60a5fa" />
        </linearGradient>
        <linearGradient id="bg3" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#10b981" /><stop offset="100%" stopColor="#34d399" />
        </linearGradient>
        <linearGradient id="bg4" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#f59e0b" /><stop offset="100%" stopColor="#fcd34d" />
        </linearGradient>
        <linearGradient id="bg5" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ec4899" /><stop offset="100%" stopColor="#f9a8d4" />
        </linearGradient>
      </defs>
      <circle cx="250" cy="30" r="60" fill="url(#bg1)" opacity="0.15" />
      <circle cx="20" cy="190" r="50" fill="url(#bg2)" opacity="0.18" />
      <circle cx="270" cy="180" r="45" fill="url(#bg3)" opacity="0.13" />
      <circle cx="-10" cy="70" r="48" fill="url(#bg4)" opacity="0.14" />
      <circle cx="140" cy="-10" r="40" fill="url(#bg5)" opacity="0.12" />
      <circle cx="220" cy="100" r="26" fill="url(#bg2)" opacity="0.22" />
      <circle cx="55" cy="40" r="20" fill="url(#bg3)" opacity="0.28" />
      <circle cx="185" cy="12" r="8" fill="url(#bg1)" opacity="0.55" />
      <circle cx="260" cy="68" r="6" fill="url(#bg2)" opacity="0.50" />
      <rect x="96" y="70" width="88" height="110" rx="4" fill="url(#bg1)" opacity="0.90" />
      <rect x="104" y="80" width="18" height="18" rx="2" fill="white" opacity="0.85" />
      <rect x="130" y="80" width="18" height="18" rx="2" fill="white" opacity="0.85" />
      <rect x="158" y="80" width="18" height="18" rx="2" fill="white" opacity="0.85" />
      <rect x="104" y="108" width="18" height="18" rx="2" fill="white" opacity="0.85" />
      <rect x="130" y="108" width="18" height="18" rx="2" fill="white" opacity="0.85" />
      <rect x="158" y="108" width="18" height="18" rx="2" fill="white" opacity="0.85" />
      <rect x="126" y="145" width="28" height="35" rx="3" fill="white" opacity="0.90" />
      <polygon points="88,72 140,44 192,72" fill="url(#bg2)" opacity="0.80" />
      <line x1="140" y1="44" x2="140" y2="28" stroke="url(#bg1)" strokeWidth="2.5" />
      <rect x="140" y="28" width="18" height="11" rx="1" fill="url(#bg5)" opacity="0.90" />
    </svg>
  )
}

function OrganizerActiveIllustration() {
  return (
    <svg viewBox="0 0 280 220" fill="none" xmlns="http://www.w3.org/2000/svg"
      style={{ width: '100%', maxWidth: '300px', overflow: 'visible', display: 'block' }}>
      <defs>
        <linearGradient id="ba1" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#10b981" /><stop offset="100%" stopColor="#34d399" />
        </linearGradient>
        <linearGradient id="ba2" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#aa3bff" /><stop offset="100%" stopColor="#c084fc" />
        </linearGradient>
        <linearGradient id="baShield" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#10b981" /><stop offset="100%" stopColor="#059669" />
        </linearGradient>
      </defs>
      <circle cx="250" cy="30" r="60" fill="url(#ba1)" opacity="0.12" />
      <circle cx="20" cy="190" r="50" fill="url(#ba2)" opacity="0.15" />
      <circle cx="140" cy="108" r="52" fill="url(#ba1)" opacity="0.12" />
      <path d="M140 62 L172 76 L172 110 C172 132 140 148 140 148 C140 148 108 132 108 110 L108 76 Z"
        fill="url(#baShield)" opacity="0.92" />
      <path d="M140 74 L164 85 L164 110 C164 126 140 138 140 138 C140 138 116 126 116 110 L116 85 Z"
        fill="white" opacity="0.12" />
      <path d="M124 108 L136 120 L158 92" stroke="white" strokeWidth="5"
        strokeLinecap="round" strokeLinejoin="round" fill="none" />
    </svg>
  )
}

export function ApplyOrganizerFlow() {
  const navigate = useNavigate()
  const { account } = useAuth()
  const [form, setForm] = useState({
    brand_name: '', inn: '', comment: '',
    // реквизиты для выплат — по ним менеджер переводит выручку после мероприятия
    legal_name: '', kpp: '', settlement_account: '', bik: '', bank_name: '',
  })
  const [agreed, setAgreed] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    if (account?.is_organizer) { setStatus('organizer'); return }
    getMyOrganizerRequests().catch(() => []).then(requests => {
      const list = Array.isArray(requests) ? requests : []
      const hasActive = list.some(r => r.status === 'pending' || r.status === 'approved')
      setStatus(hasActive ? 'pending' : 'form')
    })
  }, [account])

  if (status === 'checking') return null

  if (status === 'organizer') {
    return (
      <div className={styles.devise}>
        <div className={styles.deviseMain} style={{ textAlign: 'center' }}>
          <div className={styles.title}>Статус организатора активен</div>
          <p className={styles.subtitle} style={{ marginTop: 8 }}>
            Ваш аккаунт уже имеет статус организатора. Вы можете создавать мероприятия,
            продавать билеты и управлять аудиторией.
          </p>
          <div className={styles.activeBadges} style={{ justifyContent: 'center' }}>
            <span className={styles.activeBadge}>Создание событий</span>
            <span className={styles.activeBadge}>Продажа билетов</span>
            <span className={styles.activeBadge}>Аналитика</span>
          </div>
          <button className={styles.btnAuth} onClick={() => navigate('/profile')}>Перейти в профиль</button>
          <button className={styles.btnOutline} onClick={() => navigate('/events')}>К мероприятиям</button>
          <div style={{ marginTop: 20 }}>
            <a href="/organizer-agreement" target="_blank" rel="noopener noreferrer" className={styles.agreementLink}>
              Агентский договор-оферта
            </a>
          </div>
        </div>
        <div className={styles.deviseSub}>
          <OrganizerActiveIllustration />
          <div className={styles.deviseSubTitle}>Добро пожаловать в бизнес</div>
          <div className={styles.deviseSubNote}>
            Ваш аккаунт верифицирован и готов к работе.<br />
            Начните создавать события прямо сейчас.
          </div>
        </div>
      </div>
    )
  }

  if (status === 'pending') {
    return (
      <div className={styles.devise}>
        <div className={styles.deviseMain}>
          <div className={styles.successIcon}>⏳</div>
          <div className={styles.title}>Заявка на рассмотрении</div>
          <p className={styles.successNote}>
            Ваша заявка получена и находится на рассмотрении. Мы пришлём
            уведомление на электронную почту в течение 1–3 рабочих дней.
          </p>
          <button className={styles.btnAuth} onClick={() => navigate('/profile')}>Вернуться в профиль</button>
        </div>
        <div className={styles.deviseSub}>
          <OrganizerIllustration />
          <div className={styles.deviseSubTitle}>Скоро вы сможете создавать события</div>
          <div className={styles.deviseSubNote}>
            Продавайте билеты, управляйте аудиторией<br />и развивайте свой бизнес на show2go
          </div>
        </div>
      </div>
    )
  }

  function handleChange(e) {
    setForm(prev => ({ ...prev, [e.target.name]: e.target.value }))
  }

  /** Реквизиты необязательны, но если заполнены — формат должен быть верным. */
  function validateRequisites(f) {
    const checks = [
      ['kpp', 9, 'КПП'],
      ['bik', 9, 'БИК'],
      ['settlement_account', 20, 'Расчётный счёт'],
    ]
    for (const [field, len, label] of checks) {
      const v = f[field]
      if (v && (!/^\d+$/.test(v) || v.length !== len)) {
        return `${label} должен содержать ${len} цифр`
      }
    }
    // либо реквизиты не заполняем вовсе, либо даём минимум для перевода
    const filled = [f.legal_name, f.settlement_account, f.bik, f.bank_name].filter(Boolean)
    if (filled.length > 0 && filled.length < 4) {
      return 'Для выплат заполните: получателя, расчётный счёт, БИК и банк — либо оставьте реквизиты пустыми'
    }
    return null
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!agreed) { setError('Необходимо принять пользовательское соглашение'); return }
    if (form.inn && (!/^\d+$/.test(form.inn) || ![10, 12].includes(form.inn.length))) {
      setError('ИНН должен содержать 10 или 12 цифр')
      return
    }
    const requisiteError = validateRequisites(form)
    if (requisiteError) { setError(requisiteError); return }
    setLoading(true)
    setError(null)
    try {
      await createOrganizerRequest(form)
      setStatus('pending')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className={styles.devise}>
      <div className={styles.deviseMain}>
        <div className={styles.title}>Организатор</div>
        <p className={styles.subtitle}>Создавайте мероприятия, продавайте билеты и управляйте аудиторией.</p>

        {error && <div className={styles.error}>{error}</div>}

        <form className={styles.form} onSubmit={handleSubmit} noValidate>
          <div className={styles.group}>
            <label className={styles.label}>Название бренда / организации *</label>
            <input type="text" name="brand_name" value={form.brand_name} onChange={handleChange}
              placeholder="ООО «Ивент Медиа»" required autoFocus />
          </div>
          <div className={styles.group}>
            <label className={styles.label}>ИНН</label>
            <input type="text" name="inn" value={form.inn} onChange={handleChange}
              placeholder="1234567890" maxLength={12} />
          </div>
          <div className={styles.group}>
            <label className={styles.label}>Комментарий</label>
            <textarea name="comment" value={form.comment} onChange={handleChange}
              placeholder="Расскажите о своей деятельности, типах мероприятий…"
              rows={4} className={styles.textarea} />
          </div>

          <div style={{
            marginTop: 4, paddingTop: 14, borderTop: '1px solid var(--border, rgba(128,128,128,.25))',
          }}>
            <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 4 }}>
              Реквизиты для выплат
            </div>
            <p style={{ fontSize: 13, opacity: 0.7, margin: '0 0 12px' }}>
              По ним мы перечисляем выручку после мероприятия — в течение 10 дней,
              за вычетом комиссии площадки 7%. Можно заполнить позже, но без них
              выплату оформить не получится.
            </p>
          </div>
          <div className={styles.group}>
            <label className={styles.label}>Получатель (наименование ЮЛ или ИП)</label>
            <input type="text" name="legal_name" value={form.legal_name} onChange={handleChange}
              placeholder="ООО «Ивент Медиа» или ИП Иванов И. И." maxLength={255} />
          </div>
          <div className={styles.group}>
            <label className={styles.label}>КПП <span style={{ opacity: .6 }}>— только для юрлиц</span></label>
            <input type="text" name="kpp" value={form.kpp} onChange={handleChange}
              placeholder="770101001" maxLength={9} inputMode="numeric" />
          </div>
          <div className={styles.group}>
            <label className={styles.label}>Расчётный счёт</label>
            <input type="text" name="settlement_account" value={form.settlement_account}
              onChange={handleChange} placeholder="40702810900000012345" maxLength={20} inputMode="numeric" />
          </div>
          <div className={styles.group}>
            <label className={styles.label}>БИК банка</label>
            <input type="text" name="bik" value={form.bik} onChange={handleChange}
              placeholder="044525225" maxLength={9} inputMode="numeric" />
          </div>
          <div className={styles.group}>
            <label className={styles.label}>Банк</label>
            <input type="text" name="bank_name" value={form.bank_name} onChange={handleChange}
              placeholder="ПАО Сбербанк" maxLength={255} />
          </div>
          <label className={styles.agreement}>
            <input type="checkbox" checked={agreed} onChange={e => setAgreed(e.target.checked)}
              className={styles.agreementCheckbox} />
            <span>
              Я принимаю условия{' '}
              <a
                href="/organizer-agreement"
                target="_blank"
                rel="noopener noreferrer"
                className={styles.agreementLink}
                onClick={e => e.stopPropagation()}
              >
                агентского договора-оферты
              </a>
            </span>
          </label>
          <button className={styles.btnAuth} type="submit" disabled={loading || !agreed}>
            {loading ? 'Отправляем…' : 'Отправить заявку'}
          </button>
          <button type="button" className={styles.btnOutline} onClick={() => navigate(-1)}>
            Вернуться в профиль
          </button>
        </form>
      </div>

      <div className={styles.deviseSub}>
        <OrganizerIllustration />
        <div className={styles.deviseSubTitle}>Станьте организатором событий</div>
        <div className={styles.deviseSubNote}>
          После проверки заявки вы получите доступ<br />
          к инструментам для создания мероприятий<br />и продажи билетов
        </div>
      </div>
    </div>
  )
}
