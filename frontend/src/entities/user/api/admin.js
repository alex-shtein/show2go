/** API пользователей — административные операции. */
import { apiFetch } from '../../../shared/api/client'

export function getAllAccounts({ limit = 20, offset = 0, search } = {}) {
  const params = new URLSearchParams({ limit, offset })
  if (search) params.set('search', search)
  return apiFetch(`/admin/accounts/?${params}`)
}

export function banAccount(id) {
  return apiFetch(`/admin/accounts/${id}/ban`, { method: 'POST' })
}

export function unbanAccount(id) {
  return apiFetch(`/admin/accounts/${id}/unban`, { method: 'POST' })
}

export function setRole(id, role) {
  return apiFetch(`/admin/accounts/${id}/set-role`, {
    method: 'POST',
    body: JSON.stringify({ role }),
  })
}

export function getAdmins() {
  return apiFetch('/admin/accounts/admins')
}
