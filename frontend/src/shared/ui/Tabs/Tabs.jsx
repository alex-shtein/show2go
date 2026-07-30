/**
 * tabs: [{ key, label, icon?, badge?, badgeMuted? }]
 * value: string — активный key
 * onChange: (key) => void
 */
import styles from './Tabs.module.css'

export function Tabs({ tabs, value, onChange }) {
  return (
    <div className={styles.tabs}>
      {tabs.map(t => (
        <button
          key={t.key}
          type="button"
          className={`${styles.tab}${value === t.key ? ` ${styles.tabActive}` : ''}`}
          onClick={() => onChange(t.key)}
        >
          {t.icon}
          {t.label}
          {t.badge > 0 && (
            <span className={`${styles.badge}${t.badgeMuted ? ` ${styles.badgeMuted}` : ''}`}>
              {t.badge}
            </span>
          )}
        </button>
      ))}
    </div>
  )
}
