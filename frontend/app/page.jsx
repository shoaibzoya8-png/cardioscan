// PUBLIC LANDING PAGE - SSG (Static Site Generation).
// Static content, no per-user data and good for SEO, so it is rendered once at build time
// and served as a plain HTML file (fastest possible load).
import Link from 'next/link'
import { CLASSES } from '@/lib/classes'

const STEPS = [
  ['1', 'Gather', 'MIT-BIH heartbeats from Kaggle, every row validated'],
  ['2', 'Clean', 'missing values, duplicates, outliers, types'],
  ['3', 'Features', 'band means, beat statistics, scaling'],
  ['4', 'Model', 'a Random Forest of 100 decision trees'],
  ['5', 'Evaluate', 'accuracy, F1, confusion matrix, ROC on unseen beats'],
]

export default function Landing() {
  return (
    <>
      <section className="hero">
        <h1>Detect arrhythmias from <span className="grad">ECG signals</span> in seconds</h1>
        <p>
          CardioScan classifies every heartbeat as Normal, Supraventricular, Ventricular, Fusion or Unknown using a
          Random Forest trained on the MIT-BIH Arrhythmia database. Upload a file, see the waveform, the confidence
          and where the model looks.
        </p>
        <div className="cta-row">
          <Link href="/register" className="btn btn-primary">Create a free account</Link>
          <Link href="/model" className="btn btn-ghost">How accurate is it?</Link>
        </div>
      </section>

      <section className="feature-grid">
        <div className="card"><h3>Upload &amp; analyze</h3><p className="muted">Drop a CSV, TXT or NPY file with one heartbeat per row, or try a random test beat.</p></div>
        <div className="card"><h3>Understand the result</h3><p className="muted">Class probabilities, a confidence ring, and a flag for beats that need a human review.</p></div>
        <div className="card"><h3>Trust the numbers</h3><p className="muted">Confusion matrix, ROC curves and per-class metrics, all computed on a held-out test set.</p></div>
      </section>

      <section className="section">
        <h2 className="section-title">How the model is built</h2>
        <ol className="steps">
          {STEPS.map(([n, title, text]) => (
            <li key={n} className="card step"><span className="code-badge small">{n}</span><div><strong>{title}</strong><p className="muted small">{text}</p></div></li>
          ))}
        </ol>
      </section>

      <section className="section">
        <h2 className="section-title">The five heartbeat classes</h2>
        <div className="legend-grid">
          {CLASSES.map((c) => (
            <div key={c.id} className="legend-card" style={{ '--chip': c.color }}>
              <span className="code-badge small">{c.code}</span>
              <div><strong>{c.name}</strong><p>{c.description}</p></div>
            </div>
          ))}
        </div>
      </section>
    </>
  )
}
