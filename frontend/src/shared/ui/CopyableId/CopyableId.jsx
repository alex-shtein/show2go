/** Значение с кнопкой копирования (id/реквизиты). Опционально — ссылка и обычный шрифт. */
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { RiFileCopyLine } from 'react-icons/ri'
import styles from './CopyableId.module.css'

export function CopyableId({ label, value, href, mono = true }) {
  const [copied, setCopied] = useState(false)
  if (!value) return null

  function copy() {
    navigator.clipboard?.writeText(String(value)).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    })
  }

  return (
    <div className={`${styles.row}${mono ? '' : ' ' + styles.rowPlain}`}>
      {label && <span className={styles.label}>{label}:</span>}
      {href
        ? <Link to={href} className={styles.link}>{value}</Link>
        : <span className={styles.value}>{value}</span>}
      <button
        type="button"
        title="Скопировать"
        className={`${styles.btn}${copied ? ' ' + styles.btnCopied : ''}`}
        onClick={copy}
      >
        <RiFileCopyLine />
      </button>
      {copied && <span className={styles.copied}>Скопировано</span>}
    </div>
  )
}
