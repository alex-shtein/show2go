/** Утилиты форматирования дат в русской локали. */

/** «1 января 2025, 14:30» */
export function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return '—'
  return d.toLocaleDateString('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

/** «1 янв. 14:30» — без года, для хронологически близких дат */
export function formatDateTimeShort(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return '—'
  return d.toLocaleDateString('ru-RU', {
    day: 'numeric', month: 'short',
    hour: '2-digit', minute: '2-digit',
  })
}

/** «1 янв. 2025» — без времени */
export function formatDateShort(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('ru-RU', {
    day: 'numeric', month: 'short', year: 'numeric',
  })
}

/** «01.01.2025» — числовой формат */
export function formatDateNumeric(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return '—'
  return d.toLocaleDateString('ru-RU', {
    day: '2-digit', month: '2-digit', year: 'numeric',
  })
}

/** true если дата начала события уже прошла */
export function isPastEvent(event) {
  return event?.starts_at ? new Date(event.starts_at) < new Date() : false
}

/** «Бесплатно» / «500 ₽» / «от 500 ₽» */
export function formatTicketPrice(price, { from = false } = {}) {
  const n = Number(price)
  if (n === 0) return 'Бесплатно'
  const formatted = n.toLocaleString('ru-RU')
  return from ? `от ${formatted} ₽` : `${formatted} ₽`
}
