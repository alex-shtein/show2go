/** Скелетон списка заявок организаторов (стопка карточек). */
import { Skeleton } from '../../../../shared/ui/Skeleton'
import styles from './RequestsSkeleton.module.css'

function RequestCardSkeleton() {
  return (
    <div className={styles.card}>
      <div className={styles.head}>
        <Skeleton circle width={40} height={40} />
        <Skeleton width="35%" height={16} radius={6} />
      </div>
      <div className={styles.meta}>
        <Skeleton width={140} height={13} radius={6} />
        <Skeleton width={110} height={13} radius={6} />
        <Skeleton width={90} height={13} radius={6} />
      </div>
      <Skeleton width="100%" height={56} radius={10} />
      <div className={styles.actions}>
        <Skeleton width={120} height={36} radius={20} />
        <Skeleton width={120} height={36} radius={20} />
      </div>
    </div>
  )
}

export function RequestsSkeleton({ count = 4 }) {
  return (
    <div className={styles.list}>
      {Array.from({ length: count }).map((_, i) => <RequestCardSkeleton key={i} />)}
    </div>
  )
}
