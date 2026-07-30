/** Общий каркас страниц авторизации: форма слева, иллюстрация справа. */
import { AuthIllustration } from './AuthIllustration'
import styles from './Auth.module.css'

export function AuthLayout({ title, note, children }) {
  return (
    <div className={styles.page}>
      <div className={styles.devise}>
        <div className={styles.deviseMain}>
          {children}
        </div>
        <div className={styles.deviseSub}>
          <AuthIllustration />
          <div className={styles.deviseSubTitle}>{title}</div>
          <div className={styles.deviseSubNote}>{note}</div>
        </div>
      </div>
    </div>
  )
}
