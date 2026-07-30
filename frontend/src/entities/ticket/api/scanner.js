/** Публичный API сканера — без авторизации, без JWT. */

async function publicFetch(path, options = {}) {
  const res = await fetch(`/api/v1${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options.headers },
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const error = new Error(err.message || err.detail || 'Ошибка запроса')
    error.status = res.status
    throw error
  }
  return res.status === 204 ? null : res.json()
}

export function activateScannerLink(token) {
  return publicFetch(`/scanner/${token}/activate`, { method: 'POST' })
}

export function scanWithSession(token, qrToken) {
  return publicFetch(`/scanner/${token}/scan`, {
    method: 'POST',
    body: JSON.stringify({ qr_token: qrToken }),
  })
}
