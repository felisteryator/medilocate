import axios from 'axios'

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')
export const SESSION_STORAGE_KEY = 'medilocate.session'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { Accept: 'application/json' },
  timeout: 15000,
})

function readSession() {
  try {
    return JSON.parse(sessionStorage.getItem(SESSION_STORAGE_KEY) || 'null')
  } catch {
    return null
  }
}

function publishSessionEvent(name, detail) {
  if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent(name, { detail }))
}

api.interceptors.request.use((config) => {
  if (config.skipAuth || !config.authRequired) return config
  const session = readSession()
  if (session?.access) config.headers.Authorization = `Bearer ${session.access}`
  return config
})

let refreshPromise = null

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const config = error.config
    if (!error.response || error.response.status !== 401 || !config || config._retry || config.skipAuth || !config.authRequired) {
      return Promise.reject(error)
    }

    const session = readSession()
    if (!session?.refresh) return Promise.reject(error)

    const requestAuthorization = config.headers?.Authorization || config.headers?.get?.('Authorization')
    if (session.access && requestAuthorization && requestAuthorization !== `Bearer ${session.access}`) {
      config._retry = true
      config.headers.Authorization = `Bearer ${session.access}`
      return api(config)
    }

    config._retry = true
    try {
      if (!refreshPromise) {
        refreshPromise = axios.post(`${API_BASE_URL}/accounts/token/refresh/`, { refresh: session.refresh }, {
          headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
          timeout: 15000,
        }).then(({ data }) => {
          const nextSession = { ...readSession(), ...data }
          sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(nextSession))
          publishSessionEvent('medilocate:session-updated', nextSession)
          return nextSession
        }).finally(() => { refreshPromise = null })
      }
      const nextSession = await refreshPromise
      config.headers.Authorization = `Bearer ${nextSession.access}`
      if (config.url?.includes('/accounts/logout/') && nextSession.refresh && typeof config.data === 'string') {
        try {
          const payload = JSON.parse(config.data)
          config.data = JSON.stringify({ ...payload, refresh: nextSession.refresh })
        } catch {
          // Keep the request body as supplied if it is not JSON.
        }
      }
      return api(config)
    } catch {
      try {
        sessionStorage.removeItem(SESSION_STORAGE_KEY)
      } catch {
        // The request still fails cleanly if storage is unavailable.
      }
      publishSessionEvent('medilocate:session-expired')
      return Promise.reject(error)
    }
  },
)

export function getApiErrorMessage(error, fallback = 'The request could not be completed. Please try again.') {
  if (axios.isCancel(error)) return 'Request canceled.'
  if (!error.response) {
    return error.code === 'ECONNABORTED'
      ? 'The server took too long to respond. Please try again.'
      : 'Could not connect to MediLocate. Check that the server is running and try again.'
  }

  const data = error.response.data
  if (typeof data?.detail === 'string') return data.detail
  if (data && typeof data === 'object') {
    const messages = Object.entries(data).map(([field, value]) => {
      const text = Array.isArray(value) ? value.join(' ') : String(value)
      return field === 'non_field_errors' ? text : `${field.replaceAll('_', ' ')}: ${text}`
    })
    if (messages.length) return messages.join(' ')
  }
  return fallback
}

// A sleeping server can take up to a minute to wake. Ask again after a
// timeout (up to 5 tries, about 75 seconds) so the page keeps showing
// "loading" instead of an error. Any other error is thrown straight away.
export async function retryWhileWaking(request, attempts = 5) {
  for (let attempt = 1; ; attempt += 1) {
    try {
      return await request()
    } catch (error) {
      const timedOut = error.message?.startsWith('The server took too long')
      if (!timedOut || attempt >= attempts) throw error
    }
  }
}

export function throwApiError(error, fallback) {
  if (axios.isCancel(error)) {
    const canceled = new Error('Request canceled.')
    canceled.name = 'AbortError'
    throw canceled
  }
  throw new Error(getApiErrorMessage(error, fallback))
}
