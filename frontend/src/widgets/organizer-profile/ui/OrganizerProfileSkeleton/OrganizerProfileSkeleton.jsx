/** Скелетон профиля организатора: баннер, аватар, бренд-блок, мета и сетка событий. */
import { Skeleton, CardGridSkeleton } from '../../../../shared/ui/Skeleton'
import styles from './OrganizerProfileSkeleton.module.css'

export function OrganizerProfileSkeleton() {
  return (
    <div>
      <Skeleton className={styles.banner} radius={0} animated={false} />

      <div className={styles.header}>
        <Skeleton className={styles.avatar} circle width={108} height={108} animated={false} />
      </div>

      <div className={styles.identity}>
        <Skeleton width="45%" height={22} radius={6} />
        <Skeleton width="28%" height={14} radius={6} />
      </div>

      <Skeleton className={styles.brand} height={88} radius={14} />

      <div className={styles.meta}>
        <Skeleton width={130} height={14} radius={6} />
        <Skeleton width={100} height={14} radius={6} />
      </div>

      <CardGridSkeleton count={6} />
    </div>
  )
}
