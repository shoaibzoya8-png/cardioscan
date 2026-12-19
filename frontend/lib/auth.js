// Small helpers for the JWT kept in localStorage.
// Trade-off (explain in the viva): localStorage is simple but readable by JavaScript (XSS risk);
// httpOnly cookies are safer but need extra server work. The token is short-lived (30 min).
const TOKEN_KEY = 'cardioscan_token'

export function getToken() {
  try { return window.localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export function setToken(token) {
  try { window.localStorage.setItem(TOKEN_KEY, token) } catch { /* storage blocked: user stays logged in only in memory */ }
}
export function clearToken() {
  try { window.localStorage.removeItem(TOKEN_KEY) } catch { /* ignore */ }
}

// Read the payload of a JWT (no signature check - the server does that on every request).
export function decodeJwt(token) {
  try {
    const part = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    return JSON.parse(decodeURIComponent(escape(atob(part))))
  } catch { return null }
}

export function isExpired(token) {
  const p = decodeJwt(token)
  return !p || !p.exp || p.exp * 1000 <= Date.now()
}
