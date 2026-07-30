/** Скелетон каталога событий: грид силуэтов карточек на всю страницу. */
import { Skeleton } from '../../../../shared/ui/Skeleton'
import gridStyles from '../EventsCatalog/EventsCatalog.module.css'
import styles from './EventsCatalogSkeleton.module.css'

function EventCardSkeleton() {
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
        <Skeleton height={12} width="45%" radius={6} />
      </div>
    </div>
  )
}

export function EventsCatalogSkeleton({ count = 9 }) {
  return (
    <div className={gridStyles.grid}>
      {Array.from({ length: count }).map((_, i) => <EventCardSkeleton key={i} />)}
    </div>
  )
}
