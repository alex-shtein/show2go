/** API событий — пользовательские операции. */
import { apiFetch } from '../../../shared/api/client'

export function getEvents({ category, city, search, limit = 20, offset = 0, organizer_id } = {}) {
  const params = new URLSearchParams()
  if (category) params.set('category', category)
  if (city) params.set('city', city)
  if (search) params.set('search', search)
  if (organizer_id) params.set('organizer_id', organizer_id)
  params.set('limit', limit)
  params.set('offset', offset)
  return apiFetch(`/events?${params.toString()}`)
}

export function getEvent(id) {
  return apiFetch(`/events/${id}`)
}

export function getEventsByIds(ids) {
  if (!ids || ids.length === 0) return Promise.resolve([])
  return apiFetch(`/events/batch?ids=${ids.join(',')}`)
}

export function getMyEvents({ limit = 20, offset = 0 } = {}) {
  return apiFetch(`/events/my?limit=${limit}&offset=${offset}`)
}

export function createEvent(data) {
  return apiFetch('/events/', { method: 'POST', body: JSON.stringify(data) })
}

export function updateEvent(id, data) {
  return apiFetch(`/events/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function deleteEvent(id) {
  return apiFetch(`/events/${id}`, { method: 'DELETE' })
}

export function publishEvent(id) {
  return apiFetch(`/events/${id}/publish`, { method: 'POST' })
}

export function cancelEvent(id) {
  return apiFetch(`/events/${id}/cancel`, { method: 'POST' })
}

export function getEventsCount({ category, city, search } = {}) {
  const params = new URLSearchParams()
  if (category) params.set('category', category)
  if (city) params.set('city', city)
  if (search) params.set('search', search)
  return apiFetch(`/events/count?${params.toString()}`)
}

export function searchEvents(query) {
  const params = new URLSearchParams({ search: query })
  return apiFetch(`/events?${params.toString()}`)
}

export function uploadEventPhoto(file) {
  const form = new FormData()
  form.append('data', file)
  return apiFetch('/events/photos', { method: 'POST', body: form })
}

export function getCashbackPercent() {
  return apiFetch('/settings/cashback')
}

export function getCommissionPercent() {
  return apiFetch('/settings/commission')
}

export function getFavoriteEvents({ limit = 20, offset = 0 } = {}) {
  return apiFetch(`/favorites/events?limit=${limit}&offset=${offset}`)
}

/** Из переданных id вернуть те, что в избранном (проверка по показанной странице). */
export function checkFavorites(eventIds) {
  return apiFetch('/favorites/check', {
    method: 'POST',
    body: JSON.stringify({ event_ids: eventIds }),
  })
}

export function addFavorite(eventId) {
  return apiFetch('/favorites/', {
    method: 'POST',
    body: JSON.stringify({ event_id: eventId }),
  })
}

export function removeFavorite(eventId) {
  return apiFetch(`/favorites/${eventId}`, { method: 'DELETE' })
}
