/** Базовый fetch с Bearer-токеном и авто-рефрешем по 401. */

let isRefreshing = false
let refreshQueue = []

async function tryRefresh() {
  const refreshToken = localStorage.getItem('refreshToken')
  if (!refreshToken) return null

  try {
    const res = await fetch('/api/v1/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    })
    if (!res.ok) {
      localStorage.removeItem('accessToken')
      localStorage.removeItem('refreshToken')
      return null
    }
    const data = await res.json()
    localStorage.setItem('accessToken', data.access_token)
    localStorage.setItem('refreshToken', data.refresh_token)
    return data.access_token
  } catch {
    return null
  }
}

export async function apiFetch(path, options = {}) {
  const token = localStorage.getItem('accessToken')
  const isFormData = options.body instanceof FormData
  const headers = isFormData
    ? { ...options.headers }
    : { 'Content-Type': 'application/json', ...options.headers }
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`/api/v1${path}`, { ...options, headers })

  if (res.status === 401 && !options._retried && !path.startsWith('/auth/')) {
    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        refreshQueue.push(async (newToken) => {
          if (!newToken) { reject(Object.assign(new Error(''), { status: 401 })); return }
          try { resolve(await apiFetch(path, { ...options, _retried: true })) }
          catch (e) { reject(e) }
        })
      })
    }

    isRefreshing = true
    const newToken = await tryRefresh()
    isRefreshing = false

    const queue = refreshQueue.splice(0)
    queue.forEach(cb => cb(newToken))

    if (!newToken) {
      window.dispatchEvent(new Event('auth:logout'))
      throw Object.assign(new Error(''), { status: 401 })
    }

    return apiFetch(path, { ...options, _retried: true })
  }

  if (res.status === 403) {
    const body = await res.json().catch(() => ({}))
    if (body.code === 'account_banned') {
      window.dispatchEvent(new Event('auth:banned'))
      throw Object.assign(new Error('Аккаунт заблокирован'), { status: 403 })
    }
    const error = new Error(body.message || 'Нет доступа')
    error.status = 403
    throw error
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    let message = err.message
    if (!message && err.extra?.length) {
      const first = err.extra[0]
      if (first.message === 'Field required') {
        if (first.key === 'email') message = 'Введите email'
        else if (first.key === 'password') message = 'Введите пароль'
        else message = 'Заполните все поля'
      } else if (first.key === 'email') {
        message = 'Некорректный email'
      } else {
        message = first.message.replace(/^Value error, /, '')
      }
    }
    if (!message) message = err.detail || 'Ошибка запроса'
    const error = new Error(message)
    error.status = res.status
    throw error
  }

  return res.status === 204 ? null : res.json()
}
