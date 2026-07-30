/** Утилиты для работы с JWT на клиенте (без верификации подписи). */

export function decodeJwtPayload(token) {
  try {
    const base64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    return JSON.parse(atob(base64))
  } catch {
    return null
  }
}

export function secondsUntilExpiry(token) {
  const payload = decodeJwtPayload(token)
  if (!payload?.exp) return -1
  return payload.exp - Math.floor(Date.now() / 1000)
}
