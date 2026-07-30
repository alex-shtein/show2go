/** Полноэкранный оверлей для заблокированного аккаунта. */
import { useNavigate } from 'react-router-dom'
import { RiLockLine } from 'react-icons/ri'
import { useAuth } from '../entities/user/model/auth-context'

export function BannedOverlay() {
  const { logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/auth/login', { replace: true })
  }

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 9999,
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'rgba(0, 0, 0, 0.85)', backdropFilter: 'blur(8px)',
    }}>
      <div style={{
        background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: '16px',
        padding: '40px 32px', maxWidth: '380px', width: '100%', textAlign: 'center',
        display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px',
      }}>
        <div style={{
          width: '64px', height: '64px', borderRadius: '50%',
          background: 'rgba(244, 33, 46, 0.12)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <RiLockLine style={{ fontSize: '32px', color: 'var(--danger, #f4212e)' }} />
        </div>
        <div>
          <div style={{ fontSize: '20px', fontWeight: 700, marginBottom: '8px' }}>Профиль заморожен</div>
          <div style={{ fontSize: '14px', color: 'var(--text-muted)', lineHeight: 1.5 }}>
            Ваш аккаунт заблокирован администратором.<br />
            Обратитесь в поддержку для уточнения деталей.
          </div>
        </div>
        <button onClick={handleLogout} style={{
          marginTop: '8px', width: '100%', padding: '12px', borderRadius: '10px', border: 'none',
          background: 'var(--danger, #f4212e)', color: '#fff', fontWeight: 600, fontSize: '15px', cursor: 'pointer',
        }}>
          Выйти
        </button>
      </div>
    </div>
  )
}
