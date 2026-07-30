/** Поле ввода города с выпадающими подсказками из списка городов России. */
import { useState, useRef, useCallback } from 'react'
import { RUSSIAN_CITIES } from '../../config'
import { useClickOutside } from '../../lib/hooks/useClickOutside'
import styles from './CityAutocomplete.module.css'

export function CityAutocomplete({ value, onChange, placeholder = 'Город', inputStyle, inputClassName }) {
  const [suggestions, setSuggestions] = useState([])
  const [open, setOpen] = useState(false)
  const wrapRef = useRef(null)

  useClickOutside(wrapRef, useCallback(() => setOpen(false), []))

  function handleInput(e) {
    const q = e.target.value
    onChange(q)
    if (q.trim().length === 0) {
      setSuggestions([])
      setOpen(false)
      return
    }
    const filtered = RUSSIAN_CITIES.filter(c =>
      c.toLowerCase().startsWith(q.toLowerCase())
    ).slice(0, 8)
    setSuggestions(filtered)
    setOpen(filtered.length > 0)
  }

  function handleSelect(city) {
    onChange(city)
    setSuggestions([])
    setOpen(false)
  }

  return (
    <div className={styles.wrap} ref={wrapRef}>
      <input
        type="text"
        value={value}
        onChange={handleInput}
        placeholder={placeholder}
        style={inputStyle}
        className={inputClassName}
        autoComplete="off"
      />
      {open && (
        <ul className={styles.list}>
          {suggestions.map(city => (
            <li
              key={city}
              className={styles.item}
              onMouseDown={() => handleSelect(city)}
            >
              {city}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
