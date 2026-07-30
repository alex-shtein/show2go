/** Карточка бренда организатора: название, ИНН, сайт, лого. */
import { RiLinkM } from 'react-icons/ri'
import styles from './OrganizerCard.module.css'

export function OrganizerCard({ brandName, inn, websiteUrl, logoUrl }) {
  if (!brandName && !inn && !websiteUrl) return null
  return (
    <div className={styles.card}>
      {logoUrl && (
        <img src={logoUrl} alt={brandName} className={styles.logo} />
      )}
      <div className={styles.info}>
        {brandName && <div className={styles.name}>{brandName}</div>}
        <div className={styles.meta}>
          {inn && <span className={styles.inn}>ИНН {inn}</span>}
          {websiteUrl && (
            <a className={styles.link} href={/^https?:\/\//.test(websiteUrl) ? websiteUrl : `https://${websiteUrl}`} target="_blank" rel="noopener noreferrer">
              <RiLinkM /> {websiteUrl.replace(/^https?:\/\//, '')}
            </a>
          )}
        </div>
      </div>
    </div>
  )
}
