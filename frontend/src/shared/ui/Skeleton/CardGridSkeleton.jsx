/** Переиспользуемый скелетон сетки карточек событий/билетов. */
import { Skeleton } from './Skeleton'
import styles from './CardGridSkeleton.module.css'

function CardSkeleton() {
  return (
    <div className={styles.card}>
      <Skeleton className={styles.cover} radius={0} />
      <div className={styles.body}>
        <Skeleton height={16} width="80%" radius={6} />
        <div className={styles.badges}>
          <Skeleton height={18} width={64} radius={40} />
          <Skeleton height={18} width={40} radius={40} />
        </div>
        <Skeleton height={12} width="55%" radius={6} />
      </div>
    </div>
  )
}

export function CardGridSkeleton({ count = 9 }) {
  return (
    <div className={styles.grid}>
      {Array.from({ length: count }).map((_, i) => <CardSkeleton key={i} />)}
    </div>
  )
}
