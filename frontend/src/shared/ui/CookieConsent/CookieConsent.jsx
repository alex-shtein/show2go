import { useState, useEffect } from 'react'
import { RiInformationLine } from 'react-icons/ri'
import styles from './CookieConsent.module.css'

const STORAGE_KEY = 'cookie_consent_accepted'

export function CookieConsent() {
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    if (!localStorage.getItem(STORAGE_KEY)) {
      const t = setTimeout(() => setVisible(true), 800)
      return () => clearTimeout(t)
    }
  }, [])

  function accept() {
    localStorage.setItem(STORAGE_KEY, '1')
    setVisible(false)
  }

  if (!visible) return null

  return (
    <div className={`${styles.card} ${styles.visible}`}>
      <div className={styles.icon}>
        <RiInformationLine />
      </div>

      <div className={styles.title}>Мы используем cookies</div>

      <p className={styles.text}>
        Сайт использует файлы cookie для корректной работы и улучшения качества
        обслуживания.{' '}
        <a href="/cookie-policy" target="_blank" rel="noopener noreferrer" className={styles.link}>
          Подробнее
        </a>
      </p>

      <button className={styles.acceptBtn} onClick={accept}>
        Принять
      </button>
    </div>
  )
}
