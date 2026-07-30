import { RiSearchLine } from 'react-icons/ri'
import styles from './SearchInput.module.css'

export function SearchInput({ value, onChange, placeholder, maxWidth, onEnter }) {
  return (
    <div className={styles.wrap} style={maxWidth ? { maxWidth } : undefined}>
      <RiSearchLine className={styles.icon} />
      <input
        className={styles.input}
        type="text"
        placeholder={placeholder}
        value={value}
        onChange={e => onChange(e.target.value)}
        onKeyDown={e => { if (e.key === 'Enter' && onEnter) { e.preventDefault(); onEnter() } }}
        autoComplete="off"
      />
    </div>
  )
}
