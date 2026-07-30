/** Layout для страниц авторизации: полный экран. */
import { Outlet } from 'react-router-dom'
import styles from '../../pages/auth/Auth.module.css'

export function AuthLayout() {
  return (
    <div className={styles.shell}>
      <Outlet />
    </div>
  )
}
