'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import HeartbeatLogo from '@/components/HeartbeatLogo'
import { useAuth } from '@/hooks/useAuth'

const PUBLIC_LINKS = [
  { href: '/', label: 'Home' },
  { href: '/model', label: 'Model' },
  { href: '/leaderboard', label: 'Leaderboard' },
]
const PRIVATE_LINKS = [
  { href: '/dashboard', label: 'Analyze' },
  { href: '/metrics', label: 'Metrics' },
  { href: '/history', label: 'History' },
]

export default function Navbar() {
  const pathname = usePathname()
  const { user, ready, logout } = useAuth()

  const links = [...PUBLIC_LINKS, ...(user ? PRIVATE_LINKS : []), ...(user?.role === 'admin' ? [{ href: '/admin', label: 'Admin' }] : [])]

  // on a protected page RequireAuth sends the user home; on a public page they simply stay
  const onLogout = () => logout(true)

  return (
    <header className="topbar">
      <Link href="/" className="brand" aria-label="CardioScan home">
        <HeartbeatLogo />
        <div>
          <strong>CardioScan</strong>
          <span>ECG Arrhythmia Detection</span>
        </div>
      </Link>

      <nav className="nav segmented" aria-label="Main">
        {links.map((l) => (
          <Link key={l.href} href={l.href} className={pathname === l.href ? 'active' : ''}>{l.label}</Link>
        ))}
      </nav>

      <div className="user-area">
        {!ready ? null : user ? (
          <>
            <span className="user-chip" title={user.email}>{user.full_name}{user.role === 'admin' && <b>admin</b>}</span>
            <button className="btn btn-ghost" onClick={onLogout}>Log out</button>
          </>
        ) : (
          <>
            <Link href="/login" className="btn btn-ghost">Log in</Link>
            <Link href="/register" className="btn btn-primary">Sign up</Link>
          </>
        )}
      </div>
    </header>
  )
}
