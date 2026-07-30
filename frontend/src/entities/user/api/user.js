/** API профиля пользователя. */
import { apiFetch } from '../../../shared/api/client'

export function getMe() {
  return apiFetch('/accounts/me')
}

export function updateMe(data) {
  return apiFetch('/accounts/me', {
    method: 'PATCH',
    body: JSON.stringify(data),
  })
}

export function uploadAvatar(file) {
  const form = new FormData()
  form.append('file', file)
  return apiFetch('/accounts/me/avatar', { method: 'POST', body: form })
}
