'use client'
// ADMIN - CSR, role = admin only (RequireAuth role="admin" + the API answers 403 to non-admins).
import { useCallback, useEffect, useState } from 'react'
import ErrorAlert from '@/components/ErrorAlert'
import FormInput from '@/components/FormInput'
import Loader from '@/components/Loader'
import RequireAuth from '@/components/RequireAuth'
import { useAuth } from '@/hooks/useAuth'
import { useFetch } from '@/hooks/useFetch'
import * as api from '@/lib/api'
import { CLASSES, pct } from '@/lib/classes'
import { hasErrors, validateEmail, validateName, validatePassword } from '@/lib/validators'

const fmt = (iso) => (iso ? new Date(iso).toLocaleString() : '—')

// ------------------------------------------------------------------ users (CRUD) -----------
function UsersTab() {
  const { user: me } = useAuth()
  const { data: users, error, loading, reload } = useFetch(api.listUsers)
  const [actionError, setActionError] = useState('')
  const [form, setForm] = useState({ full_name: '', email: '', password: '', role: 'user' })
  const [touched, setTouched] = useState({})
  const [busy, setBusy] = useState(false)

  const errors = { full_name: validateName(form.full_name), email: validateEmail(form.email), password: validatePassword(form.password) }
  const shown = (f) => (touched[f] ? errors[f] : '')
  const onChange = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }))
  const onBlur = (e) => setTouched((t) => ({ ...t, [e.target.name]: true }))

  const act = async (fn) => {
    setActionError('')
    try { await fn(); reload() } catch (e) { setActionError(e.message) }
  }

  const onCreate = async (e) => {
    e.preventDefault()
    setTouched({ full_name: true, email: true, password: true })
    if (hasErrors(errors)) return
    setBusy(true)
    await act(async () => {
      await api.createUser({ ...form, email: form.email.trim(), full_name: form.full_name.trim() })
      setForm({ full_name: '', email: '', password: '', role: 'user' })
      setTouched({})
    })
    setBusy(false)
  }

  return (
    <>
      <ErrorAlert title="Action failed." message={actionError} onDismiss={() => setActionError('')} />
      <section className="card">
        <h3>Users</h3>
        {loading ? <Loader message="Loading users…" /> : error ? <ErrorAlert title="Could not load users." message={error} onRetry={reload} /> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Active</th><th>Created</th><th /></tr></thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>{u.full_name}</td>
                    <td className="mono small">{u.email}</td>
                    <td>
                      <select className="select" value={u.role} disabled={u.id === me.id}
                        onChange={(e) => act(() => api.updateUser(u.id, { role: e.target.value }))} aria-label={`Role of ${u.email}`}>
                        <option value="user">user</option><option value="admin">admin</option>
                      </select>
                    </td>
                    <td>
                      <label className="switch">
                        <input type="checkbox" checked={u.is_active} disabled={u.id === me.id}
                          onChange={(e) => act(() => api.updateUser(u.id, { is_active: e.target.checked }))} />
                        <span className="switch-track"><span /></span>
                      </label>
                    </td>
                    <td className="mono small">{fmt(u.created_at)}</td>
                    <td>
                      <button className="btn btn-ghost danger" disabled={u.id === me.id}
                        onClick={() => window.confirm(`Delete ${u.email}?`) && act(() => api.deleteUser(u.id))}>Delete</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <form className="card form wide" onSubmit={onCreate} noValidate>
        <h3>Add a user</h3>
        <div className="form-row">
          <FormInput label="Full name" name="full_name" value={form.full_name} onChange={onChange} onBlur={onBlur} error={shown('full_name')} />
          <FormInput label="Email" name="email" type="email" value={form.email} onChange={onChange} onBlur={onBlur} error={shown('email')} />
        </div>
        <div className="form-row">
          <FormInput label="Password" name="password" type="password" autoComplete="new-password" value={form.password} onChange={onChange} onBlur={onBlur} error={shown('password')} />
          <div className="form-field">
            <label htmlFor="field-role">Role</label>
            <select id="field-role" name="role" className="select" value={form.role} onChange={onChange}>
              <option value="user">user</option><option value="admin">admin</option>
            </select>
          </div>
        </div>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Adding…' : 'Add user'}</button>
      </form>
    </>
  )
}

// ------------------------------------------------------------------ all prediction logs -----
function LogsTab() {
  const { data, error, loading, reload } = useFetch(api.getLogs)
  if (loading) return <Loader message="Loading logs…" />
  if (error) return <ErrorAlert title="Could not load logs." message={error} onRetry={reload} />
  return (
    <section className="card">
      <h3>Prediction logs of all users</h3>
      <div className="table-wrap">
        <table>
          <thead><tr><th>When</th><th>User</th><th>Input</th><th>Beats</th><th>Abnormal</th><th>Main class</th><th>Model</th></tr></thead>
          <tbody>
            {data.items.map((l) => {
              const c = CLASSES[l.summary.dominant_class]
              return (
                <tr key={l.id}>
                  <td className="mono small">{fmt(l.created_at)}</td>
                  <td className="mono small">{l.user_email}</td>
                  <td>{l.filename}</td>
                  <td className="mono">{l.num_beats}</td>
                  <td className="mono">{l.summary.abnormal_beats} <span className="muted">({pct(l.summary.abnormal_ratio, 0)})</span></td>
                  <td><span className="pill" style={{ '--chip': c.color }}><i className="dot" />{c.name}</span></td>
                  <td className="mono small">{l.model_version}</td>
                </tr>
              )
            })}
            {!data.items.length && <tr><td colSpan={7} className="muted center">No predictions yet.</td></tr>}
          </tbody>
        </table>
      </div>
      <p className="muted small note">Showing {data.items.length} of {data.total} runs.</p>
    </section>
  )
}

// ------------------------------------------------------------------ model: reload / retrain --
function ModelTab() {
  const [status, setStatus] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [trees, setTrees] = useState(100)

  const refresh = useCallback(() => api.getModelStatus().then(setStatus).catch((e) => setError(e.message)), [])
  useEffect(() => { refresh() }, [refresh])

  // poll while a retraining job is running
  useEffect(() => {
    if (status?.retrain.state !== 'running') return
    const t = setInterval(refresh, 4000)
    return () => clearInterval(t)
  }, [status, refresh])

  const run = async (fn, okText) => {
    setError(''); setMessage('')
    try { await fn(); setMessage(okText); refresh() } catch (e) { setError(e.message) }
  }

  if (!status && !error) return <Loader message="Loading model status…" />
  const running = status?.retrain.state === 'running'
  return (
    <section className="card">
      <h3>Model management</h3>
      <ErrorAlert title="Failed." message={error} onDismiss={() => setError('')} />
      {message && <p className="ok-text">{message}</p>}
      {status && (
        <>
          <div className="stats" style={{ marginBottom: 18 }}>
            <div className={`stat ${status.loaded ? 'good' : 'warn'}`}><span className="stat-label">Loaded model</span><strong className="stat-value small-value">{status.model_version ?? 'none'}</strong></div>
            <div className="stat"><span className="stat-label">Trees</span><strong className="stat-value">{status.n_estimators ?? '—'}</strong></div>
            <div className={`stat ${status.retrain.state === 'error' ? 'warn' : ''}`}><span className="stat-label">Retraining</span><strong className="stat-value small-value">{status.retrain.state}</strong><span className="stat-hint">{status.retrain.message}</span></div>
          </div>
          <div className="row-actions">
            <button className="btn btn-ghost" onClick={() => run(api.reloadModel, 'Model reloaded from disk.')}>Reload model from disk</button>
            <label className="field inline">
              <span className="muted small">Trees</span>
              <input className="num" type="number" min={10} max={500} value={trees} onChange={(e) => setTrees(Number(e.target.value))} />
            </label>
            <button className="btn btn-primary" disabled={running || trees < 10 || trees > 500}
              onClick={() => run(() => api.retrainModel(trees), 'Retraining started in the background.')}>
              {running ? 'Training…' : 'Retrain model'}
            </button>
          </div>
          <p className="muted small note">Retraining re-runs all five pipeline stages on the CSV files in <code>backend/data/raw/</code> (a few minutes on the full dataset), then loads the new model and stores its metrics.</p>
        </>
      )}
    </section>
  )
}

const TABS = [['users', 'Users'], ['logs', 'Prediction logs'], ['model', 'Model']]

function AdminPanel() {
  const [tab, setTab] = useState('users')
  return (
    <div className="page-single">
      <div className="row-between">
        <h1 className="page-title">Admin</h1>
        <div className="segmented" role="tablist">
          {TABS.map(([id, label]) => (
            <button key={id} role="tab" aria-selected={tab === id} className={tab === id ? 'active' : ''} onClick={() => setTab(id)}>{label}</button>
          ))}
        </div>
      </div>
      <div className="result-stack">
        {tab === 'users' && <UsersTab />}
        {tab === 'logs' && <LogsTab />}
        {tab === 'model' && <ModelTab />}
      </div>
    </div>
  )
}

export default function AdminPage() {
  return (
    <RequireAuth role="admin">
      <AdminPanel />
    </RequireAuth>
  )
}
