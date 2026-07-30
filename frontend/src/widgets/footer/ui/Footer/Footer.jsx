/** Подвал основных страниц: контакты, реквизиты, ©. */
import {
  RiMailLine,
  RiPhoneLine,
} from 'react-icons/ri'
import styles from './Footer.module.css'

export function Footer() {
  return (
    <footer className={styles.footer}>
      <div className={styles.inner}>
        <div className={styles.contacts}>
          <a href="mailto:support@show2go.ru" className={styles.contact}>
            <RiMailLine /> support@show2go.ru
          </a>
          <a href="tel:+79966641539" className={styles.contact}>
            <RiPhoneLine /> +7 (996) 664-15-39
          </a>
        </div>

        <div className={styles.legal}>
          <span>ООО «ЭВЕНТ ДЕВЕЛОПМЕНТ» · ОГРН 1263300003780</span>
          <span>601654, Владимирская область, г. Александров, ул. Октябрьская, д. 6/5</span>
        </div>

        <span className={styles.copy}>© 2026 Show2Go</span>
      </div>
    </footer>
  )
}
