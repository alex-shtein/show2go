/** API аутентификации пользователя. */
import { apiFetch } from '../../../shared/api/client'

export function register({ first_name, last_name, username, email, gender, birth_date, password, password_confirm, accepted_terms, accepted_privacy }) {
  return apiFetch('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ first_name, last_name, username, email, gender, birth_date: birth_date || null, password, password_confirm, accepted_terms, accepted_privacy }),
  })
}

export function verifyCode({ email, code }) {
  return apiFetch('/auth/verify-code', {
    method: 'POST',
    body: JSON.stringify({ email, code }),
  })
}

export function resendCode({ email }) {
  return apiFetch('/auth/resend-code', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })
}

export function login({ email, password }) {
  return apiFetch('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function logout() {
  return apiFetch('/auth/logout', { method: 'POST' })
}

export function refreshTokens({ refresh_token }) {
  return apiFetch('/auth/refresh', {
    method: 'POST',
    body: JSON.stringify({ refresh_token }),
  })
}

export function forgotPassword(email) {
  return apiFetch('/auth/forgot-password', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })
}

export function resetPassword({ token, new_password }) {
  return apiFetch('/auth/reset-password', {
    method: 'POST',
    body: JSON.stringify({ token, new_password }),
  })
}
