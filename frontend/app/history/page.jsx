'use client'
// PREDICTION HISTORY - CSR. A list rendered with keys, loaded from GET /history (the user's own runs).
import RequireAuth from '@/components/RequireAuth'
import EmptyState from '@/components/EmptyState'
import ErrorAlert from '@/components/ErrorAlert'
import Loader from '@/components/Loader'
import { useFetch } from '@/hooks/useFetch'
import { getHistory } from '@/lib/api'
import { CLASSES, pct } from '@/lib/classes'

const fmt = (iso) => new Date(iso).toLocaleString()

function HistoryList() {
  const { data, error, loading, reload } = useFetch(getHistory)
  if (loading) return <Loader message="Loading your history…" />
  if (error) return <ErrorAlert title="Could not load history." message={error} onRetry={reload} />
  if (!data.items.length) return <EmptyState title="No analyses yet">Run your first analysis on the Analyze page.</EmptyState>
  return (
    <section className="card">
      <div className="table-wrap">
        <table>
          <thead><tr><th>When</th><th>Input</th><th>Beats</th><th>Abnormal</th><th>Needs review</th><th>Main class</th><th>Model</th></tr></thead>
          <tbody>
            {data.items.map((h) => {
              const c = CLASSES[h.summary.dominant_class]
              return (
                <tr key={h.id}>
                  <td className="mono small">{fmt(h.created_at)}</td>
                  <td>{h.filename}</td>
                  <td className="mono">{h.num_beats.toLocaleString()}</td>
                  <td className="mono">{h.summary.abnormal_beats} <span className="muted">({pct(h.summary.abnormal_ratio, 0)})</span></td>
                  <td className="mono">{h.summary.review_beats}</td>
                  <td><span className="pill" style={{ '--chip': c.color }}><i className="dot" />{c.name}</span></td>
                  <td className="mono small">{h.model_version}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p className="muted small note">Showing {data.items.length} of {data.total} analyses.</p>
    </section>
  )
}

export default function HistoryPage() {
  return (
    <RequireAuth>
      <div className="page-single">
        <h1 className="page-title">Your analyses</h1>
        <HistoryList />
      </div>
    </RequireAuth>
  )
}
