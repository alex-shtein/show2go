/** Бейдж роли пользователя. */
import { ROLE_LABELS, Role } from '../../model'
import styles from './RoleBadge.module.css'

export function RoleBadge({ role }) {
  if (!role || role === Role.USER) return null
  return (
    <span className={`${styles.badge} ${styles[role] ?? ''}`}>
      {ROLE_LABELS[role] ?? role}
    </span>
  )
}
