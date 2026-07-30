/** Шапка страницы. Проп admin переключает набор кнопок (пользователь vs admin-панель). */
import { Link } from 'react-router-dom'
import { RiArrowLeftLine, RiDashboardLine, RiCalendarEventLine } from 'react-icons/ri'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { WalletWidget } from '../WalletWidget/WalletWidget'
import { ProfileMenu } from '../ProfileMenu/ProfileMenu'
import { Tooltip } from '../../../../shared/ui/Tooltip'
import styles from './Header.module.css'

export function Header({ title, children, className = 'app-header', onBack, backLabel, admin = false }) {
  const { account } = useAuth()

  return (
    <div className={className}>
      {!admin && onBack && !backLabel && (
        <Tooltip text="Назад">
          <button className={`${styles.iconBtn} ${styles.iconBtnBack}`} onClick={onBack} aria-label="Назад">
            <RiArrowLeftLine />
          </button>
        </Tooltip>
      )}
      <div className={styles.titleGroup}>
        <span className={styles.title}>{title ?? children}</span>
        {!admin && onBack && backLabel && (
          <button className={styles.backRight} onClick={onBack}>
            <RiArrowLeftLine /> {backLabel}
          </button>
        )}
      </div>
      <div className={styles.auth}>
        {account && <WalletWidget />}
        {admin ? (
          <Tooltip text="Перейти на сайт">
            <Link to="/events" className={styles.iconBtn}>
              <RiCalendarEventLine />
            </Link>
          </Tooltip>
        ) : (account?.role === 'admin' || account?.role === 'superadmin') && (
          <Tooltip text="Панель управления">
            <Link to="/admin/dashboard" className={styles.iconBtn}>
              <RiDashboardLine />
            </Link>
          </Tooltip>
        )}
        {!account && !admin && (
          <>
            <Link to="/auth/login" className={`${styles.btn} ${styles.btnOutline}`}>Войти</Link>
            <Link to="/auth/register" className={`${styles.btn} ${styles.btnFilled}`}>Регистрация</Link>
          </>
        )}
        <ProfileMenu />
      </div>
    </div>
  )
}
