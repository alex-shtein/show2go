/** Поле даты с выпадающим календарём-дропдауном. */
import { useState, useRef, useEffect, useMemo, useCallback } from 'react'
import { useClickOutside } from '../../lib/hooks/useClickOutside'
import { RiArrowLeftSLine, RiArrowRightSLine, RiCloseLine, RiArrowUpSLine, RiArrowDownSLine } from 'react-icons/ri'
import styles from './DatePickerInput.module.css'

const MONTHS_RU = [
  'Январь','Февраль','Март','Апрель','Май','Июнь',
  'Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь',
]
const MONTHS_RU_GEN = [
  'Января','Февраля','Марта','Апреля','Мая','Июня',
  'Июля','Августа','Сентября','Октября','Ноября','Декабря',
]
const WEEK_DAYS = ['Пн','Вт','Ср','Чт','Пт','Сб','Вс']

function toStr(d) {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function buildCells(year, month) {
  const firstDay = new Date(year, month, 1)
  const lastDay  = new Date(year, month + 1, 0)
  const startDow = (firstDay.getDay() + 6) % 7
  const cells = []
  for (let i = startDow - 1; i >= 0; i--) cells.push({ date: new Date(year, month, -i), type: 'prev' })
  for (let d = 1; d <= lastDay.getDate(); d++) cells.push({ date: new Date(year, month, d), type: 'current' })
  const remainder = (7 - (cells.length % 7)) % 7
  for (let d = 1; d <= remainder; d++) cells.push({ date: new Date(year, month + 1, d), type: 'next' })
  return cells
}

function formatDisplay(dateStr) {
  if (!dateStr) return ''
  const [y, m, d] = dateStr.split('-').map(Number)
  return `${d} ${MONTHS_RU_GEN[m - 1]} ${y}`
}

const IS_MOBILE = typeof window !== 'undefined' && window.matchMedia('(max-width: 599px)').matches

function TimeSpinner({ value, onChange }) {
  const [h, m] = (value || '12:00').split(':').map(Number)
  const [hDraft, setHDraft] = useState(null)
  const [mDraft, setMDraft] = useState(null)

  function commit(newH, newM) {
    const hh = String(((newH % 24) + 24) % 24).padStart(2, '0')
    const mm = String(((newM % 60) + 60) % 60).padStart(2, '0')
    onChange(`${hh}:${mm}`)
  }

  function handleHChange(e) {
    const raw = e.target.value.replace(/\D/g, '').slice(0, 2)
    setHDraft(raw)
    if (raw.length === 2) commit(Math.min(23, Math.max(0, parseInt(raw, 10))), m)
  }

  function handleMChange(e) {
    const raw = e.target.value.replace(/\D/g, '').slice(0, 2)
    setMDraft(raw)
    if (raw.length === 2) commit(h, Math.min(59, Math.max(0, parseInt(raw, 10))))
  }

  const hDisplay = hDraft !== null ? hDraft : String(h).padStart(2, '0')
  const mDisplay = mDraft !== null ? mDraft : String(m).padStart(2, '0')

  return (
    <div className={styles.timeRow}>
      <span className={styles.timeLabel}>Время</span>
      <div className={styles.spinner}>
        <div className={styles.spinnerCol}>
          <button type="button" className={styles.spinnerBtn} onClick={() => { setHDraft(null); commit(h + 1, m) }}><RiArrowUpSLine /></button>
          <input className={styles.spinnerInput} inputMode="numeric" value={hDisplay}
            onChange={handleHChange} onBlur={() => { if (hDraft !== null) { const n = parseInt(hDraft, 10); commit(isNaN(n) ? h : Math.min(23, Math.max(0, n)), m); setHDraft(null) } }}
            onFocus={e => { setHDraft(String(h).padStart(2, '0')); e.target.select() }} maxLength={2} />
          <button type="button" className={styles.spinnerBtn} onClick={() => { setHDraft(null); commit(h - 1, m) }}><RiArrowDownSLine /></button>
        </div>
        <span className={styles.spinnerSep}>:</span>
        <div className={styles.spinnerCol}>
          <button type="button" className={styles.spinnerBtn} onClick={() => { setMDraft(null); commit(h, m + 5) }}><RiArrowUpSLine /></button>
          <input className={styles.spinnerInput} inputMode="numeric" value={mDisplay}
            onChange={handleMChange} onBlur={() => { if (mDraft !== null) { const n = parseInt(mDraft, 10); commit(h, isNaN(n) ? m : Math.min(59, Math.max(0, n))); setMDraft(null) } }}
            onFocus={e => { setMDraft(String(m).padStart(2, '0')); e.target.select() }} maxLength={2} />
          <button type="button" className={styles.spinnerBtn} onClick={() => { setMDraft(null); commit(h, m - 5) }}><RiArrowDownSLine /></button>
        </div>
      </div>
    </div>
  )
}

export function DatePickerInput({ value, onChange, placeholder = 'Выбрать дату', withTime = false, timeValue = '', onTimeChange }) {
  const today = useMemo(() => { const d = new Date(); d.setHours(0,0,0,0); return d }, [])
  const [open, setOpen] = useState(false)
  const [year, setYear] = useState(today.getFullYear())
  const [month, setMonth] = useState(today.getMonth())
  const wrapRef = useRef(null)

  useClickOutside(wrapRef, useCallback(() => setOpen(false), []))

  const cells = useMemo(() => buildCells(year, month), [year, month])
  const todayStr = toStr(today)

  function prevMonth() {
    if (month === 0) { setYear(y => y - 1); setMonth(11) } else setMonth(m => m - 1)
  }
  function nextMonth() {
    if (month === 11) { setYear(y => y + 1); setMonth(0) } else setMonth(m => m + 1)
  }

  function handleDay(cell) {
    if (cell.type !== 'current') return
    const str = toStr(cell.date)
    onChange(value === str ? null : str)
    if (!withTime) setOpen(false)
  }

  return (
    <div className={styles.wrap} ref={wrapRef}>
      <div className={`${styles.input}${open ? ` ${styles.inputOpen}` : ''}`}
        onClick={() => setOpen(o => !o)}>
        <span className={`${styles.inputText}${!value ? ` ${styles.inputPlaceholder}` : ''}`}>
          {value ? (withTime ? `${formatDisplay(value)}, ${timeValue || '00:00'}` : formatDisplay(value)) : placeholder}
        </span>
        {value && (
          <button className={styles.clear} type="button" onClick={e => { e.stopPropagation(); onChange(null) }} aria-label="Сбросить">
            <RiCloseLine />
          </button>
        )}
      </div>

      {open && (
        <div className={styles.dropdown}>
          <div className={styles.nav}>
            <button className={styles.navBtn} type="button" onClick={prevMonth}><RiArrowLeftSLine /></button>
            <span className={styles.navTitle}>{MONTHS_RU[month]} {year}</span>
            <button className={styles.navBtn} type="button" onClick={nextMonth}><RiArrowRightSLine /></button>
          </div>
          <div className={styles.weekdays}>{WEEK_DAYS.map(d => <div key={d} className={styles.weekday}>{d}</div>)}</div>
          <div className={styles.days}>
            {cells.map((cell, i) => {
              const str = toStr(cell.date)
              return (
                <button key={i} type="button"
                  className={[styles.day, cell.type !== 'current' && styles.dayMuted, cell.date < today && styles.dayDisabled, str === todayStr && styles.dayToday, str === value && styles.daySelected].filter(Boolean).join(' ')}
                  onClick={() => handleDay(cell)} disabled={cell.type !== 'current'}>
                  {cell.date.getDate()}
                </button>
              )
            })}
          </div>
          {withTime && (
            IS_MOBILE
              ? <div className={styles.timeRow}><span className={styles.timeLabel}>Время</span><input type="time" className={styles.timeInputNative} value={timeValue} onChange={e => onTimeChange?.(e.target.value)} /></div>
              : <TimeSpinner value={timeValue} onChange={v => onTimeChange?.(v)} />
          )}
        </div>
      )}
    </div>
  )
}
