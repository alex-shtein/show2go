/** Панель фильтров событий. */
import { useState, useRef, useCallback, useEffect } from 'react'
import { useClickOutside } from '../../../../shared/lib/hooks/useClickOutside'
import { RiSearchLine, RiLayoutGridLine, RiListCheck2, RiArrowDownSLine, RiRefreshLine } from 'react-icons/ri'
import { DatePickerInput } from '../../../../shared/ui/DatePickerInput'
import { CityAutocomplete } from '../../../../shared/ui/CityAutocomplete'
import { Tooltip } from '../../../../shared/ui/Tooltip'
import { CATEGORIES as CATEGORY_LIST } from '../../../../shared/config'
import { searchEvents } from '../../../../entities/event/api/user'
import styles from './FiltersPanel.module.css'

const CATEGORIES = [
  { value: '', label: 'Все категории' },
  ...CATEGORY_LIST.map(c => ({ value: c, label: c })),
]

const SORT_OPTIONS = [
  { value: 'date_asc',   label: 'По дате (ближайшие)' },
  { value: 'date_desc',  label: 'По дате (дальние)' },
  { value: 'price_asc',  label: 'По цене (дешевле)' },
  { value: 'price_desc', label: 'По цене (дороже)' },
  { value: 'name_asc',   label: 'По названию (А-Я)' },
]

function pluralEvents(n) {
  if (n % 100 >= 11 && n % 100 <= 19) return 'событий'
  const r = n % 10
  if (r === 1) return 'событие'
  if (r >= 2 && r <= 4) return 'события'
  return 'событий'
}

function EventSearchAutocomplete({ value, onChange }) {
  const [suggestions, setSuggestions] = useState([])
  const [open, setOpen] = useState(false)
  const wrapRef = useRef(null)
  const timerRef = useRef(null)

  useClickOutside(wrapRef, useCallback(() => setOpen(false), []))

  function handleInput(e) {
    const q = e.target.value
    onChange(q)
    clearTimeout(timerRef.current)
    if (q.trim().length < 2) { setSuggestions([]); setOpen(false); return }
    timerRef.current = setTimeout(async () => {
      try {
        const results = await searchEvents(q)
        const titles = [...new Set((results ?? []).map(ev => ev.title))].slice(0, 6)
        setSuggestions(titles)
        setOpen(titles.length > 0)
      } catch {}
    }, 300)
  }

  return (
    <div className={styles.searchAutocomplete} ref={wrapRef}>
      <input className={styles.searchInput} type="text" placeholder="Поиск событий"
        value={value} onChange={handleInput} autoComplete="off" />
      {open && (
        <ul className={styles.searchDropdown}>
          {suggestions.map(title => (
            <li key={title} className={styles.searchDropdownItem}
              onMouseDown={() => { onChange(title); setSuggestions([]); setOpen(false) }}>
              {title}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function CategoryDropdown({ value, onChange }) {
  const [open, setOpen] = useState(false)
  const wrapRef = useRef(null)
  const menuRef = useRef(null)
  useClickOutside(wrapRef, useCallback(() => setOpen(false), []))
  const current = CATEGORIES.find(c => c.value === value) ?? CATEGORIES[0]

  // Скроллбар меню виден только во время прокрутки (как на основной странице).
  useEffect(() => {
    if (!open) return
    const el = menuRef.current
    if (!el) return
    let timer
    function onScroll() {
      el.classList.add('is-scrolling')
      clearTimeout(timer)
      timer = setTimeout(() => el.classList.remove('is-scrolling'), 900)
    }
    el.addEventListener('scroll', onScroll, { passive: true })
    return () => { el.removeEventListener('scroll', onScroll); clearTimeout(timer) }
  }, [open])

  return (
    <div className={styles.catDropdown} ref={wrapRef}>
      <button type="button" className={styles.catTrigger} onClick={() => setOpen(o => !o)}>
        <span>{current.label}</span>
        <RiArrowDownSLine className={`${styles.sortChevron}${open ? ' ' + styles.sortChevronOpen : ''}`} />
      </button>
      {open && (
        <ul className={styles.catMenu} ref={menuRef}>
          {CATEGORIES.map(c => (
            <li key={c.value}
              className={`${styles.sortMenuItem}${c.value === value ? ' ' + styles.sortMenuItemActive : ''}`}
              onMouseDown={() => { onChange(c.value); setOpen(false) }}>
              {c.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function SortDropdown({ value, onChange }) {
  const [open, setOpen] = useState(false)
  const wrapRef = useRef(null)
  useClickOutside(wrapRef, useCallback(() => setOpen(false), []))
  const current = SORT_OPTIONS.find(o => o.value === value) ?? SORT_OPTIONS[0]

  return (
    <div className={styles.sortDropdown} ref={wrapRef}>
      <button type="button" className={styles.sortTrigger} onClick={() => setOpen(o => !o)}>
        <span>{current.label}</span>
        <RiArrowDownSLine className={`${styles.sortChevron}${open ? ' ' + styles.sortChevronOpen : ''}`} />
      </button>
      {open && (
        <ul className={styles.sortMenu}>
          {SORT_OPTIONS.map(o => (
            <li key={o.value}
              className={`${styles.sortMenuItem}${o.value === value ? ' ' + styles.sortMenuItemActive : ''}`}
              onMouseDown={() => { onChange(o.value); setOpen(false) }}>
              {o.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export function FiltersPanel({ filters, onChange, onReset, viewMode, onViewModeChange, selectedDate, onDateChange, count, sortBy, onSortChange }) {
  const hasActiveFilters = Boolean(
    filters.search || filters.category || filters.city ||
    filters.priceMin || filters.priceMax || selectedDate
  )

  return (
    <div className={styles.panel}>
      <div className={styles.searchWrap}>
        <RiSearchLine className={styles.searchIcon} />
        <EventSearchAutocomplete value={filters.search} onChange={val => onChange({ ...filters, search: val })} />
      </div>

      <div className={styles.rowMain}>
        <div className={styles.group}>
          <label className={styles.label}>Категория</label>
          <CategoryDropdown value={filters.category} onChange={val => onChange({ ...filters, category: val })} />
        </div>
        <div className={styles.group}>
          <label className={styles.label}>Город</label>
          <CityAutocomplete value={filters.city} onChange={val => onChange({ ...filters, city: val })} placeholder="Любой" />
        </div>
        <div className={styles.group}>
          <label className={styles.label}>Дата</label>
          <DatePickerInput value={selectedDate} onChange={onDateChange} placeholder="Любая дата" />
        </div>
      </div>

      <div className={styles.rowActions}>
        <div className={styles.group}>
          <label className={styles.label}>Цена</label>
          <div className={styles.priceRange}>
            <input type="number" placeholder="от" min="0" value={filters.priceMin}
              onChange={e => onChange({ ...filters, priceMin: e.target.value })} />
            <span className={styles.priceSep}>—</span>
            <input type="number" placeholder="до" min="0" value={filters.priceMax}
              onChange={e => onChange({ ...filters, priceMax: e.target.value })} />
          </div>
        </div>
        <div className={styles.actions}>
          {hasActiveFilters && (
            <button className={styles.resetBtn} onClick={onReset}>
              <RiRefreshLine /> Сбросить
            </button>
          )}
          <div className={styles.viewToggle}>
            <Tooltip text="Сетка">
              <button
                className={`${styles.viewBtn}${viewMode === 'grid' ? ' ' + styles.viewBtnActive : ''}`}
                onClick={() => onViewModeChange('grid')}>
                <RiLayoutGridLine />
              </button>
            </Tooltip>
            <Tooltip text="Список">
              <button
                className={`${styles.viewBtn}${viewMode === 'list' ? ' ' + styles.viewBtnActive : ''}`}
                onClick={() => onViewModeChange('list')}>
                <RiListCheck2 />
              </button>
            </Tooltip>
          </div>
        </div>
      </div>

      <div className={styles.resultsRow}>
        <span className={styles.count}>Найдено: {count} {pluralEvents(count)}</span>
        <div className={styles.sort}>
          <label className={styles.label}>Сортировать:</label>
          <SortDropdown value={sortBy} onChange={onSortChange} />
        </div>
      </div>
    </div>
  )
}
