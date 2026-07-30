/** API организаторов — административные операции. */
import { apiFetch } from '../../../shared/api/client'

export function getOrganizerRequests({ status = 'pending', limit = 20, offset = 0 } = {}) {
  const params = new URLSearchParams({ status, limit, offset })
  return apiFetch(`/admin/organizer-requests/?${params}`)
}

export function approveRequest(id) {
  return apiFetch(`/admin/organizer-requests/${id}/approve`, { method: 'POST' })
}

export function rejectRequest(id, { admin_comment } = {}) {
  return apiFetch(`/admin/organizer-requests/${id}/reject`, {
    method: 'POST',
    body: JSON.stringify({ admin_comment }),
  })
}
