/** Переиспользуемый скелетон таблицы-списка (заголовок + строки). */
import { Skeleton } from './Skeleton'
import styles from './TableSkeleton.module.css'

export function TableSkeleton({ columns = 4, rows = 8 }) {
  const cols = `repeat(${columns}, 1fr)`
  return (
    <div className={styles.list}>
      <div className={styles.header} style={{ gridTemplateColumns: cols }}>
        {Array.from({ length: columns }).map((_, i) => (
          <Skeleton key={i} height={12} width="60%" radius={6} />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} className={styles.row} style={{ gridTemplateColumns: cols }}>
          {Array.from({ length: columns }).map((_, c) => (
            <Skeleton key={c} height={14} width={c === 0 ? '85%' : '60%'} radius={6} />
          ))}
        </div>
      ))}
    </div>
  )
}
