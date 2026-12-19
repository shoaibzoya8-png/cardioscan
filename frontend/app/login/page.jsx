'use client'
// LOGIN - CSR (form driven, no SEO need). Controlled form with client-side validation.
import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import ErrorAlert from '@/components/ErrorAlert'
import FormInput from '@/components/FormInput'
import { useAuth } from '@/hooks/useAuth'
import { hasErrors, validateEmail } from '@/lib/validators'

// only allow redirects to pages of this site
const safeNext = (n) => (n && n.startsWith('/') && !n.startsWith('//') ? n : '/dashboard')

export default function LoginPage() {
  const router = useRouter()
  const { user, ready, login } = useAuth()
  const [form, setForm] = useState({ email: '', password: '' })
  const [touched, setTouched] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)

  const errors = { email: validateEmail(form.email), password: form.password ? '' : 'Password is required' }
  const shown = (f) => (touched[f] ? errors[f] : '')

  useEffect(() => {
    if (ready && user) router.replace(safeNext(new URLSearchParams(window.location.search).get('next')))
  }, [ready, user, router])

  const onChange = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }))
  const onBlur = (e) => setTouched((t) => ({ ...t, [e.target.name]: true }))

  const onSubmit = async (e) => {
    e.preventDefault()
    setTouched({ email: true, password: true })
    if (hasErrors(errors)) return
    setBusy(true)
    setServerError('')
    try {
      await login(form.email.trim(), form.password)
    } catch (err) {
      setServerError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-wrap">
      <form className="card form" onSubmit={onSubmit} noValidate>
        <div className="card-head"><h2>Log in</h2><p className="muted">Welcome back to CardioScan.</p></div>
        <ErrorAlert title="Login failed." message={serverError} onDismiss={() => setServerError('')} />
        <FormInput label="Email" name="email" type="email" autoComplete="email" value={form.email}
          onChange={onChange} onBlur={onBlur} error={shown('email')} />
        <FormInput label="Password" name="password" type="password" autoComplete="current-password" value={form.password}
          onChange={onChange} onBlur={onBlur} error={shown('password')} />
        <button className="btn btn-primary block" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</button>
        <p className="muted small center">No account yet? <Link href="/register">Sign up</Link></p>
      </form>
    </div>
  )
}
