import styles from './EmptyState.module.css'

export function EmptyState({ icon, title, subtitle, actionLabel, onAction, children }) {
  return (
    <div className={styles.empty}>
      {icon && <div className={styles.icon}>{icon}</div>}
      {title && <div className={styles.title}>{title}</div>}
      {subtitle && <div className={styles.subtitle}>{subtitle}</div>}
      {actionLabel && (
        <button className={styles.actionBtn} onClick={onAction}>
          {actionLabel}
        </button>
      )}
      {children}
    </div>
  )
}
