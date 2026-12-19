'use client'
// REGISTER - CSR. Controlled form: name, email, password rules, confirm password.
import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import ErrorAlert from '@/components/ErrorAlert'
import FormInput from '@/components/FormInput'
import { useAuth } from '@/hooks/useAuth'
import { register } from '@/lib/api'
import { hasErrors, validateConfirm, validateEmail, validateName, validatePassword } from '@/lib/validators'

export default function RegisterPage() {
  const router = useRouter()
  const { user, ready, login } = useAuth()
  const [form, setForm] = useState({ full_name: '', email: '', password: '', confirm: '' })
  const [touched, setTouched] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)

  const errors = {
    full_name: validateName(form.full_name),
    email: validateEmail(form.email),
    password: validatePassword(form.password),
    confirm: validateConfirm(form.password, form.confirm),
  }
  const shown = (f) => (touched[f] ? errors[f] : '')

  useEffect(() => {
    if (ready && user) router.replace('/dashboard')
  }, [ready, user, router])

  const onChange = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }))
  const onBlur = (e) => setTouched((t) => ({ ...t, [e.target.name]: true }))

  const onSubmit = async (e) => {
    e.preventDefault()
    setTouched({ full_name: true, email: true, password: true, confirm: true })
    if (hasErrors(errors)) return
    setBusy(true)
    setServerError('')
    try {
      await register(form.email.trim(), form.full_name.trim(), form.password)
      await login(form.email.trim(), form.password)       // log in right away
    } catch (err) {
      setServerError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-wrap">
      <form className="card form" onSubmit={onSubmit} noValidate>
        <div className="card-head"><h2>Create your account</h2><p className="muted">Free. Takes ten seconds.</p></div>
        <ErrorAlert title="Could not sign up." message={serverError} onDismiss={() => setServerError('')} />
        <FormInput label="Full name" name="full_name" autoComplete="name" value={form.full_name}
          onChange={onChange} onBlur={onBlur} error={shown('full_name')} />
        <FormInput label="Email" name="email" type="email" autoComplete="email" value={form.email}
          onChange={onChange} onBlur={onBlur} error={shown('email')} />
        <FormInput label="Password" name="password" type="password" autoComplete="new-password" value={form.password}
          onChange={onChange} onBlur={onBlur} error={shown('password')} hint="8+ characters with upper case, lower case and a digit" />
        <FormInput label="Repeat password" name="confirm" type="password" autoComplete="new-password" value={form.confirm}
          onChange={onChange} onBlur={onBlur} error={shown('confirm')} />
        <button className="btn btn-primary block" disabled={busy}>{busy ? 'Creating account…' : 'Sign up'}</button>
        <p className="muted small center">Already registered? <Link href="/login">Log in</Link></p>
      </form>
    </div>
  )
}
