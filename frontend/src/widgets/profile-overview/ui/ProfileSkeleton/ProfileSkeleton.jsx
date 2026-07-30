/** Скелетон профиля: баннер, аватар, имя, мета, вкладки и грид посещённых. */
import { Skeleton } from '../../../../shared/ui/Skeleton'
import styles from './ProfileSkeleton.module.css'

function AttendedCardSkeleton() {
  return (
    <div className={styles.attCard}>
      <Skeleton className={styles.attCover} radius={0} />
      <div className={styles.attBody}>
        <Skeleton width="80%" height={13} radius={6} />
        <Skeleton width="50%" height={11} radius={6} />
      </div>
    </div>
  )
}

export function ProfileSkeleton() {
  return (
    <div>
      <Skeleton className={styles.banner} radius={0} animated={false} />

      <div className={styles.header}>
        <Skeleton className={styles.avatar} circle width={108} height={108} animated={false} />
        <Skeleton width={120} height={34} radius={20} />
      </div>

      <div className={styles.identity}>
        <Skeleton width="50%" height={22} radius={6} />
        <Skeleton width="30%" height={14} radius={6} />
      </div>

      <div className={styles.meta}>
        <Skeleton width={120} height={14} radius={6} />
        <Skeleton width={90} height={14} radius={6} />
        <Skeleton width={110} height={14} radius={6} />
      </div>

      <div className={styles.divider} />

      <div className={styles.tabs}>
        <Skeleton width={90} height={16} radius={6} />
        <Skeleton width={110} height={16} radius={6} />
      </div>

      <div className={styles.grid}>
        {Array.from({ length: 6 }).map((_, i) => <AttendedCardSkeleton key={i} />)}
      </div>
    </div>
  )
}
