/** Примитивы скелетон-загрузки (силуэты). */
import styles from './Skeleton.module.css'

/**
 * Базовый силуэт-блок.
 * @param {string|number} [width] — ширина (CSS-значение или число px)
 * @param {string|number} [height] — высота
 * @param {string|number} [radius] — радиус скругления
 * @param {boolean} [circle] — круг (радиус 50%)
 */
export function Skeleton({ width, height, radius, circle = false, animated = true, className = '', style = {} }) {
  return (
    <span
      className={`${styles.skeleton} ${animated ? '' : styles.static} ${className}`}
      style={{
        width,
        height,
        borderRadius: circle ? '50%' : radius,
        ...style,
      }}
    />
  )
}

/** Силуэт круга (аватар). */
export function SkeletonCircle({ size = 40, className = '', style = {} }) {
  return <Skeleton width={size} height={size} circle className={className} style={style} />
}

/** Несколько строк текста; последняя — короче. */
export function SkeletonText({ lines = 3, gap = 8, lineHeight = 12, lastWidth = '60%' }) {
  return (
    <span className={styles.textGroup} style={{ gap }}>
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          height={lineHeight}
          radius={6}
          width={i === lines - 1 ? lastWidth : '100%'}
        />
      ))}
    </span>
  )
}
