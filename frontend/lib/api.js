// All calls to the FastAPI backend. The JWT is added automatically; a 401 logs the user out.
import { clearToken, getToken } from '@/lib/auth'

export const API_BASE = (process.env.NEXT_PUBLIC_API_URL ?? 'http://127.0.0.1:8001').trim().replace(/\/+$/, '')

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status      // 0 = backend unreachable
  }
}

const UNREACHABLE = `Cannot reach the backend at ${API_BASE}. Is the FastAPI server running?`

function readDetail(body, status) {
  const d = body?.detail
  if (Array.isArray(d)) return d.map((e) => e.msg).join(', ')
  return d || `Request failed (${status})`
}

async function send(path, { auth = true, headers = {}, ...options } = {}) {
  const token = auth ? getToken() : null
  let res
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers: { ...headers, ...(token ? { Authorization: `Bearer ${token}` } : {}) } })
  } catch {
    throw new ApiError(UNREACHABLE, 0)
  }
  if (res.status === 401 && auth) {
    clearToken()
    window.dispatchEvent(new Event('auth:expired'))     // AuthProvider logs out -> RequireAuth redirects
  }
  return res
}

async function request(path, options) {
  const res = await send(path, options)
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new ApiError(readDetail(body, res.status), res.status)
  return body
}

const json = (method, body) => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

// ---- auth -----------------------------------------------------------------------------------
export const register = (email, full_name, password) =>
  request('/register', { auth: false, ...json('POST', { email, full_name, password }) })

export const login = (email, password) =>
  request('/token', { auth: false, method: 'POST', body: new URLSearchParams({ username: email, password }) })

export const getMe = () => request('/me')

// ---- AI -------------------------------------------------------------------------------------
export const getInfo = () => request('/info')

// Free hosting puts the backend to sleep when idle; keep retrying (only on network errors) while it wakes up
export async function waitForBackend(onRetry, attempts = 18, delayMs = 5000) {
  for (let i = 1; ; i++) {
    try {
      return await getInfo()
    } catch (e) {
      if (e.status !== 0 || i >= attempts) throw e
      onRetry?.(i)
      await new Promise((r) => setTimeout(r, delayMs))
    }
  }
}

export const getSamples = () => request('/samples')
export const predictSample = (name) => request(`/predict/sample/${encodeURIComponent(name)}`, { method: 'POST' })

export function predictFile(file) {
  const form = new FormData()
  form.append('file', file)
  return request('/predict/file', { method: 'POST', body: form })
}

// The 187 values of a bundled MIT-BIH test beat, for previewing it before analysis
export async function getSampleValues(name) {
  const res = await send(`/samples/${encodeURIComponent(name)}/download`)
  if (!res.ok) throw new ApiError(`Could not load the sample (${res.status})`, res.status)
  return (await res.text()).trim().split(/[,\s]+/).map(Number)
}

// ---- metrics + history -----------------------------------------------------------------------
export const getMetrics = () => request('/metrics')
export const getHistory = (skip = 0, limit = 20) => request(`/history?skip=${skip}&limit=${limit}`)

// ---- admin ------------------------------------------------------------------------------------
export const listUsers = () => request('/admin/users')
export const createUser = (data) => request('/admin/users', json('POST', data))
export const updateUser = (id, data) => request(`/admin/users/${id}`, json('PUT', data))
export const deleteUser = async (id) => {
  const res = await send(`/admin/users/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new ApiError(readDetail(await res.json().catch(() => ({})), res.status), res.status)
}
export const getLogs = (skip = 0, limit = 30) => request(`/admin/logs?skip=${skip}&limit=${limit}`)
export const getModelStatus = () => request('/admin/model/status')
export const reloadModel = () => request('/admin/model/reload', { method: 'POST' })
export const retrainModel = (n = 100) => request(`/admin/model/retrain?n_estimators=${n}`, { method: 'POST' })
