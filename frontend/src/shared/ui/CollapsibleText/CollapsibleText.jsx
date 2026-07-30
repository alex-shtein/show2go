import { useState } from 'react'
import styles from './CollapsibleText.module.css'

const COLLAPSE_LIMIT = 200

export function CollapsibleText({ text, className }) {
  const [expanded, setExpanded] = useState(false)
  const isLong = text.length > COLLAPSE_LIMIT
  const visible = isLong && !expanded ? text.slice(0, COLLAPSE_LIMIT).trimEnd() + '…' : text
  return (
    <p className={className}>
      {visible.split('\n').map((line, i, arr) => (
        <span key={i}>{line}{i < arr.length - 1 && <br />}</span>
      ))}
      {isLong && (
        <button className={styles.showBtn} onClick={() => setExpanded(v => !v)}>
          {expanded ? 'Скрыть' : 'Показать'}
        </button>
      )}
    </p>
  )
}
