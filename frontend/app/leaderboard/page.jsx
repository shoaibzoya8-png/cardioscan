// PUBLIC MODEL LEADERBOARD - ISR (Incremental Static Regeneration).
// The page is generated statically, then Next.js quietly rebuilds it in the background at most once
// every 60 seconds (`revalidate`). When an admin retrains the model, the new version shows up here
// by itself - without rebuilding the whole site.
import { API_BASE } from '@/lib/api'
import { pct } from '@/lib/classes'

export const revalidate = 60
export const metadata = { title: 'Model leaderboard' }

async function getLeaderboard() {
  try {
    const res = await fetch(`${API_BASE}/public/leaderboard?limit=20`, { next: { revalidate: 60 } })
    return res.ok ? await res.json() : []
  } catch {
    return []
  }
}

export default async function Leaderboard() {
  const rows = await getLeaderboard()
  return (
    <div className="doc">
      <h1 className="page-title">Model leaderboard</h1>
      <p className="muted lead">Every trained model version, best macro-F1 first. Refreshes about once a minute.</p>

      {rows.length === 0 ? (
        <section className="card empty"><h2>No models yet</h2><p className="muted">Train a model and start the backend — it will appear here.</p></section>
      ) : (
        <section className="card">
          <div className="table-wrap">
            <table>
              <thead><tr><th>#</th><th>Version</th><th>Macro F1</th><th>Accuracy</th><th>Macro AUC</th><th>Trees</th><th>Trained on</th></tr></thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={r.model_version}>
                    <td className="mono">{i + 1}</td>
                    <td className="mono">{r.model_version}</td>
                    <td className="mono"><b>{pct(r.macro_f1, 2)}</b></td>
                    <td className="mono">{pct(r.accuracy, 2)}</td>
                    <td className="mono">{r.macro_auc?.toFixed(3) ?? '—'}</td>
                    <td className="mono">{r.n_estimators}</td>
                    <td className="mono">{r.n_train?.toLocaleString()} beats</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  )
}
