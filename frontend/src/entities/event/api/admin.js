/** API событий — административные операции. */
import { apiFetch } from '../../../shared/api/client'

export function getPendingEvents({ limit = 20, offset = 0 } = {}) {
  return apiFetch(`/admin/events/pending?limit=${limit}&offset=${offset}`)
}

export function approveEvent(id) {
  return apiFetch(`/admin/events/${id}/approve`, { method: 'POST' })
}

export function rejectEvent(id) {
  return apiFetch(`/admin/events/${id}/reject`, { method: 'POST' })
}

export function getEventModerationHistory({ limit = 20, offset = 0 } = {}) {
  return apiFetch(`/admin/events/history?limit=${limit}&offset=${offset}`)
}
