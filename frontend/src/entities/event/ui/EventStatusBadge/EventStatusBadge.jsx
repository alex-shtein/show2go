/** Бейдж статуса события. */
import { STATUS_LABELS } from '../../model'
import styles from './EventStatusBadge.module.css'

const STATUS_MODIFIER = {
  draft: 'draft',
  pending: 'pending',
  published: 'published',
  rejected: 'rejected',
  cancelled: 'cancelled',
}

export function EventStatusBadge({ status }) {
  return (
    <span className={`${styles.badge} ${styles[STATUS_MODIFIER[status]] ?? ''}`}>
      {STATUS_LABELS[status] ?? status}
    </span>
  )
}
