// MODEL DOCUMENTATION PAGE - SSG (rarely changing public content).
// Built once with `next build`. The accuracy numbers are fetched from the public API at BUILD time;
// to refresh them after retraining, rebuild (or use the ISR leaderboard page, which refreshes by itself).
import { API_BASE } from '@/lib/api'
import { CLASSES, pct } from '@/lib/classes'

export const metadata = { title: 'Model documentation' }

async function getModelCard() {
  try {
    const res = await fetch(`${API_BASE}/public/model-card`, { cache: 'force-cache' })
    return res.ok ? await res.json() : null
  } catch {
    return null           // backend not running while building -> show the page without numbers
  }
}

const STAGES = [
  ['Data gathering', 'gather.py', 'Reads the Kaggle "ECG Heartbeat Categorization" files (187 samples per beat + label) and validates every row with a Pydantic model. Invalid rows are logged and rejected.'],
  ['Data cleaning', 'clean.py', 'Clips values to 0–1, fills small gaps, removes rows with too much missing data, duplicates, flat lines and IQR outliers (Normal class of the training set only, so rare arrhythmias are never deleted).'],
  ['Feature engineering', 'features.py', 'Adds 23 band means and 7 beat statistics, then standardises all 217 features. Everything is fitted on the training set only and saved with joblib.'],
  ['Model', 'model.py', 'A Random Forest (100 trees) with balanced class weights, because ~83% of the beats are Normal.'],
  ['Evaluation', 'evaluate.py', 'Accuracy, precision, recall, F1, confusion matrix and ROC curves on the official held-out test set (80/20 split).'],
]

export default async function ModelPage() {
  const card = await getModelCard()
  return (
    <div className="doc">
      <h1 className="page-title">Model documentation</h1>
      <p className="muted lead">How CardioScan classifies heartbeats and how well it works.</p>

      <section className="card">
        <h3>Accuracy</h3>
        {card ? (
          <>
            <div className="stats">
              <div className="stat good"><span className="stat-label">Accuracy</span><strong className="stat-value">{pct(card.accuracy, 2)}</strong></div>
              <div className="stat"><span className="stat-label">Macro F1</span><strong className="stat-value">{pct(card.macro_f1, 1)}</strong></div>
              <div className="stat"><span className="stat-label">Weighted F1</span><strong className="stat-value">{pct(card.weighted_f1, 2)}</strong></div>
              <div className="stat"><span className="stat-label">Macro AUC</span><strong className="stat-value">{card.macro_auc?.toFixed(3) ?? '—'}</strong></div>
            </div>
            <p className="muted small note">
              Model {card.model_version} · {card.model_name} · trained on {card.n_train?.toLocaleString()} beats, tested on {card.n_test?.toLocaleString()} unseen beats.
            </p>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Class</th><th>Precision</th><th>Recall</th><th>F1</th><th>Test beats</th></tr></thead>
                <tbody>
                  {card.per_class.map((c) => (
                    <tr key={c.id}>
                      <td><span className="pill" style={{ '--chip': CLASSES[c.id].color }}><i className="dot" />{c.name}</span></td>
                      <td className="mono">{pct(c.precision)}</td><td className="mono">{pct(c.recall)}</td>
                      <td className="mono">{pct(c.f1)}</td><td className="mono">{c.support.toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <p className="muted">Accuracy numbers appear here once the model is trained and the backend was running when the site was built.</p>
        )}
      </section>

      <section className="card">
        <h3>The five pipeline stages</h3>
        <ol className="doc-list">
          {STAGES.map(([title, file, text]) => (
            <li key={title}><strong>{title}</strong> <code>{file}</code><p className="muted">{text}</p></li>
          ))}
        </ol>
      </section>

      <section className="card">
        <h3>Limits</h3>
        <ul className="explain">
          <li>The data is heavily imbalanced; rare classes (Supraventricular, Fusion) are the hardest to detect.</li>
          <li>The model sees one heartbeat at a time, not the whole recording.</li>
          <li>For research and education only — not a medical device.</li>
        </ul>
      </section>
    </div>
  )
}
