/** Аватар пользователя с фоллбэком на инициалы. */
import styles from './UserAvatar.module.css'

export function UserAvatar({ src, firstName, lastName, size = 48, className }) {
  const initials = [firstName?.[0], lastName?.[0]].filter(Boolean).join('').toUpperCase() || '?'

  return (
    <div
      className={`${styles.avatar} ${className ?? ''}`}
      style={{ width: size, height: size, fontSize: size * 0.38 }}
    >
      {src
        ? <img src={src} alt="Аватар" className={styles.img} />
        : <span className={styles.initials}>{initials}</span>
      }
    </div>
  )
}
