/** Скелетон страницы события: обложка, заголовок, мета, бейджи, описание. */
import { Skeleton } from '../../../../shared/ui/Skeleton'
import styles from './EventDetailSkeleton.module.css'

export function EventDetailSkeleton() {
  return (
    <div className={styles.wrap}>
      <Skeleton className={styles.cover} radius={0} animated={false} />
      <div className={styles.content}>
        <Skeleton width="60%" height={28} radius={8} />
        <div className={styles.metaCol}>
          <Skeleton width={220} height={14} radius={6} />
          <Skeleton width={170} height={14} radius={6} />
        </div>
        <div className={styles.badges}>
          <Skeleton width={80} height={26} radius={40} />
          <Skeleton width={56} height={26} radius={40} />
          <Skeleton width={110} height={26} radius={40} />
        </div>
        <Skeleton width="100%" height={140} radius={12} />
        <Skeleton width="100%" height={52} radius={12} />
      </div>
    </div>
  )
}
