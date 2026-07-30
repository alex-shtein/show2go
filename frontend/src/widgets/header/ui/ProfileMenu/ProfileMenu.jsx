/** Меню профиля в шапке: круглая аватарка + дропдаун (как у кошелька).
 *  Внутри: аватар (клик — сменить), тема, статус организатора, смена пароля, выход.
 *  Для гостя: тема + кнопки входа/регистрации. */
import { useState, useEffect, useRef, useCallback } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import {
  RiSunLine, RiMoonLine, RiComputerLine, RiLogoutBoxLine,
  RiUserLine, RiCameraLine, RiKeyLine, RiStarLine, RiEditLine,
} from 'react-icons/ri'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { useTheme } from '../../../../features/change-theme'
import { getMe, uploadAvatar } from '../../../../entities/user/api/user'
import { getMyOrganizer } from '../../../../entities/organizer/api/user'
import { forgotPassword } from '../../../../entities/user/api/auth'
import { UserAvatar } from '../../../../entities/user/ui/UserAvatar/UserAvatar'
import { EditProfileModal } from '../../../../features/edit-profile'
import { useClickOutside } from '../../../../shared/lib/hooks/useClickOutside'
import { ConfirmModal } from '../../../../shared/ui/ConfirmModal'
import styles from './ProfileMenu.module.css'

const THEME_OPTIONS = [
  { value: 'light',  label: 'Light',  Icon: RiSunLine },
  { value: 'dark',   label: 'Dark',   Icon: RiMoonLine },
  { value: 'system', label: 'System', Icon: RiComputerLine },
]

function ThemeRow() {
  const { theme, setTheme } = useTheme()
  return (
    <div className={styles.themeGroup}>
      {THEME_OPTIONS.map(({ value, label, Icon }) => (
        <button key={value}
          className={`${styles.themeBtn}${theme === value ? ' ' + styles.themeBtnActive : ''}`}
          onClick={() => setTheme(value)}>
          <Icon />
          <span>{label}</span>
        </button>
      ))}
    </div>
  )
}

export function ProfileMenu() {
  const { account, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [profile, setProfile] = useState(null)
  const [organizerData, setOrganizerData] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [pwdState, setPwdState] = useState('idle')
  const [logoutConfirm, setLogoutConfirm] = useState(false)
  const [editOpen, setEditOpen] = useState(false)
  const ref = useRef(null)
  const fileRef = useRef(null)

  useClickOutside(ref, useCallback(() => { if (!editOpen) setOpen(false) }, [editOpen]))

  useEffect(() => {
    if (!account) { setProfile(null); setOrganizerData(null); return }
    getMe().then(setProfile).catch(() => {})
    if (account.is_organizer) getMyOrganizer().then(setOrganizerData).catch(() => {})
  }, [account])

  async function handleAvatarPick(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file || uploading) return
    setUploading(true)
    try {
      const updated = await uploadAvatar(file)
      setProfile(updated)
    } catch {
      // не критично: аватар останется прежним
    } finally {
      setUploading(false)
    }
  }

  async function handleChangePassword() {
    if (!profile?.email || pwdState === 'loading') return
    setPwdState('loading')
    try {
      await forgotPassword(profile.email)
      setPwdState('sent')
    } catch {
      setPwdState('error')
      setTimeout(() => setPwdState('idle'), 3000)
    }
  }

  async function handleLogout() {
    await logout()
    setLogoutConfirm(false)
    setOpen(false)
    navigate('/events')
  }

  return (
    <div className={styles.widget} ref={ref}>
      <button
        className={`${styles.trigger}${open ? ' ' + styles.triggerOpen : ''}`}
        onClick={() => setOpen(v => !v)}
        aria-label="Профиль"
      >
        {account ? (
          <UserAvatar
            src={profile?.avatar_url}
            firstName={profile?.first_name}
            lastName={profile?.last_name}
            size={32}
          />
        ) : (
          <span className={styles.guestIcon}><RiUserLine /></span>
        )}
      </button>

      {open && (
        <div className={styles.dropdown} role="dialog" aria-label="Меню профиля">
          {account ? (
            <>
              {/* Шапка: аватар (клик — сменить) + имя + email */}
              <div className={styles.head}>
                <button
                  className={styles.avatarBtn}
                  onClick={() => fileRef.current?.click()}
                  disabled={uploading}
                  aria-label="Сменить аватар"
                >
                  <UserAvatar
                    src={profile?.avatar_url}
                    firstName={profile?.first_name}
                    lastName={profile?.last_name}
                    size={52}
                  />
                  <span className={styles.avatarOverlay}>
                    <RiCameraLine />
                  </span>
                  {uploading && <span className={styles.avatarUploading} />}
                </button>
                <input ref={fileRef} type="file" accept="image/*" hidden onChange={handleAvatarPick} />
                <div className={styles.headInfo}>
                  <div className={styles.headName}>
                    {profile ? `${profile.first_name} ${profile.last_name}` : '…'}
                  </div>
                  <div className={styles.headEmail}>{profile?.email ?? ''}</div>
                </div>
              </div>

              <div className={styles.divider} />

              {/* Тема */}
              <div className={styles.sectionLabel}>Тема</div>
              <ThemeRow />

              <div className={styles.divider} />

              {/* Организатор */}
              <button
                className={styles.row}
                onClick={() => { setOpen(false); navigate('/organizer/apply') }}
              >
                <RiStarLine className={styles.rowIcon} />
                <span className={styles.rowLabel}>Организатор</span>
                <span className={account.is_organizer ? styles.rowStatusActive : styles.rowStatusMuted}>
                  {account.is_organizer ? 'Активен' : 'Стать'}
                </span>
              </button>

              {/* Пароль */}
              <button
                className={styles.row}
                onClick={handleChangePassword}
                disabled={pwdState === 'loading' || !profile?.email}
              >
                <RiKeyLine className={styles.rowIcon} />
                <span className={styles.rowLabel}>Сменить пароль</span>
                <span className={styles.rowStatusMuted}>
                  {pwdState === 'loading' ? 'Отправляем…'
                    : pwdState === 'sent' ? 'Письмо отправлено'
                    : pwdState === 'error' ? 'Ошибка'
                    : ''}
                </span>
              </button>

              {/* Редактировать профиль — все прочие настройки */}
              <button
                className={styles.row}
                onClick={() => setEditOpen(true)}
                disabled={!profile}
              >
                <RiEditLine className={styles.rowIcon} />
                <span className={styles.rowLabel}>Редактировать профиль</span>
              </button>

              <div className={styles.divider} />

              {/* Выход */}
              <button className={`${styles.row} ${styles.rowDanger}`} onClick={() => setLogoutConfirm(true)}>
                <RiLogoutBoxLine className={styles.rowIcon} />
                <span className={styles.rowLabel}>Выйти из аккаунта</span>
              </button>
            </>
          ) : (
            <>
              <div className={styles.sectionLabel}>Тема</div>
              <ThemeRow />
              <div className={styles.divider} />
              <div className={styles.guestActions}>
                <Link to="/auth/login" className={styles.guestBtnOutline} onClick={() => setOpen(false)}>
                  Войти
                </Link>
                <Link to="/auth/register" className={styles.guestBtnFilled} onClick={() => setOpen(false)}>
                  Регистрация
                </Link>
              </div>
            </>
          )}
        </div>
      )}

      {logoutConfirm && (
        <ConfirmModal
          title="Выйти из аккаунта?"
          text="Вы сможете войти снова в любой момент."
          confirmLabel="Выйти"
          danger
          onConfirm={handleLogout}
          onCancel={() => setLogoutConfirm(false)}
        />
      )}

      {editOpen && profile && (
        <EditProfileModal
          profile={profile}
          isOrganizer={account.is_organizer}
          organizerData={organizerData}
          onSave={(updatedProfile, updatedOrganizer) => {
            setProfile(updatedProfile)
            if (updatedOrganizer) setOrganizerData(updatedOrganizer)
            setEditOpen(false)
          }}
          onClose={() => setEditOpen(false)}
        />
      )}
    </div>
  )
}
