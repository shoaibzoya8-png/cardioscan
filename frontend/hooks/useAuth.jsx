'use client'
// Custom hook + provider that keeps the logged-in user for the whole app.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import * as api from '@/lib/api'
import { clearToken, decodeJwt, getToken, isExpired, setToken } from '@/lib/auth'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)      // false until we checked localStorage once

  // Was the logout pressed by the user (-> go home) or forced by an expired token (-> go to login)?
  const explicitLogout = useRef(false)
  const takeExplicitLogout = useCallback(() => {
    const v = explicitLogout.current
    explicitLogout.current = false
    return v
  }, [])

  const logout = useCallback((byUser = false) => {
    explicitLogout.current = byUser === true
    clearToken()
    setUser(null)
  }, [])

  // on first load: if a valid token is stored, fetch the user behind it
  useEffect(() => {
    const token = getToken()
    if (!token || isExpired(token)) {
      clearToken()
      setReady(true)
      return
    }
    api.getMe().then(setUser).catch(() => clearToken()).finally(() => setReady(true))
  }, [])

  // a 401 from any API call (api.js) means the token expired -> log out
  useEffect(() => {
    const onExpired = () => logout(false)
    window.addEventListener('auth:expired', onExpired)
    return () => window.removeEventListener('auth:expired', onExpired)
  }, [logout])

  // log out automatically when the JWT expires
  useEffect(() => {
    if (!user) return
    const exp = decodeJwt(getToken() ?? '')?.exp
    if (!exp) return
    const timer = setTimeout(() => logout(false), Math.max(exp * 1000 - Date.now(), 0))
    return () => clearTimeout(timer)
  }, [user, logout])

  const login = useCallback(async (email, password) => {
    const { access_token } = await api.login(email, password)
    setToken(access_token)
    const me = await api.getMe()
    setUser(me)
    return me
  }, [])

  const value = useMemo(() => ({ user, ready, login, logout, takeExplicitLogout }), [user, ready, login, logout, takeExplicitLogout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
