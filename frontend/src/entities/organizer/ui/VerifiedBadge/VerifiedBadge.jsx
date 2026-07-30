/** Бейдж «Верифицированный организатор». */
import { RiVerifiedBadgeLine } from 'react-icons/ri'
import styles from './VerifiedBadge.module.css'

export function VerifiedBadge() {
  return (
    <span className={styles.badge}>
      <RiVerifiedBadgeLine />
      Верифицирован
    </span>
  )
}
