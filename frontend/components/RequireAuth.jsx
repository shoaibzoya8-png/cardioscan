'use client'
// Protects a page: not logged in -> redirect to /login (and come back afterwards);
// wrong role (e.g. a normal user on /admin) -> redirect to the dashboard.
import { useEffect } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import Loader from '@/components/Loader'
import { useAuth } from '@/hooks/useAuth'

export default function RequireAuth({ role, children }) {
  const { user, ready, takeExplicitLogout } = useAuth()
  const router = useRouter()
  const pathname = usePathname()
  const allowed = Boolean(user) && (!role || user.role === role)

  useEffect(() => {
    if (!ready) return
    if (!user) router.replace(takeExplicitLogout() ? '/' : `/login?next=${encodeURIComponent(pathname)}`)
    else if (!allowed) router.replace('/dashboard')
  }, [ready, user, allowed, router, pathname, takeExplicitLogout])

  if (!ready || !allowed) return <Loader message="Checking your session…" />
  return children
}
