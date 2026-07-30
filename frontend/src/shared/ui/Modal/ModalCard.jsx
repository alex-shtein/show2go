/** Карточка модального окна: шапка с заголовком и крестиком + прокручиваемое тело.
 *  Используется внутри <Modal>. */
import { RiCloseLine } from 'react-icons/ri'
import styles from './ModalCard.module.css'

export function ModalCard({ title, onClose, children, footer }) {
  return (
    <div className={styles.card} role="dialog" aria-modal="true" aria-label={title}>
      <div className={styles.header}>
        <span className={styles.title}>{title}</span>
        <button type="button" className={styles.close} onClick={onClose} aria-label="Закрыть">
          <RiCloseLine />
        </button>
      </div>
      <div className={styles.body}>{children}</div>
      {footer && <div className={styles.footer}>{footer}</div>}
    </div>
  )
}
