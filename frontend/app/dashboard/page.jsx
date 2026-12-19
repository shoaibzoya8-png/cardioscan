'use client'
// AI WORKSPACE DASHBOARD - CSR. Per-user data and live inference states, so it runs in the browser
// after login (the JWT is sent with every API call).
import { useEffect, useRef, useState } from 'react'
import BeatInspector from '@/components/BeatInspector'
import ErrorAlert from '@/components/ErrorAlert'
import RequireAuth from '@/components/RequireAuth'
import UploadPanel from '@/components/UploadPanel'
import { BeatTable, Distribution, LabelledConfusion, SummaryStats } from '@/components/Summary'
import { getSamples, predictFile, predictSample, waitForBackend } from '@/lib/api'
import { CLASSES } from '@/lib/classes'

function exportCsv(data) {
  const header = ['beat', 'prediction', 'confidence', 'needs_review', ...CLASSES.map((c) => `p_${c.name}`), 'true_label']
  const lines = data.results.map((r) => [
    r.index + 1, CLASSES[r.prediction].name, r.confidence.toFixed(5), r.needs_review, ...r.probabilities,
    r.true_label != null ? CLASSES[r.true_label].name : '',
  ].join(','))
  const blob = new Blob([[header.join(','), ...lines].join('\n')], { type: 'text/csv' })
  const a = Object.assign(document.createElement('a'), {
    href: URL.createObjectURL(blob),
    download: `${data.filename.replace(/\.[^.]+$/, '').replace(/\s+/g, '_')}_predictions.csv`,
  })
  a.click()
  URL.revokeObjectURL(a.href)
}

function EmptyWorkspace() {
  return (
    <section className="card empty">
      <div className="pulse-heart" aria-hidden>
        <svg viewBox="0 0 24 24" width="56" height="56"><path d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 3 4.5 6.7 4.5c2.1 0 3.6 1.2 5.3 3.1 1.7-1.9 3.2-3.1 5.3-3.1 3.7 0 5.8 3.9 4.3 7.3C19.5 16.4 12 21 12 21Z" fill="currentColor" /></svg>
      </div>
      <h2>Ready when you are</h2>
      <p className="muted">Upload an ECG file or load a random MIT-BIH heartbeat, then press Analyze. The model classifies every heartbeat into one of five AAMI classes.</p>
      <div className="legend-grid">
        {CLASSES.map((c) => (
          <div key={c.id} className="legend-card" style={{ '--chip': c.color }}>
            <span className="code-badge small">{c.code}</span>
            <div><strong>{c.name}</strong><p>{c.description}</p></div>
          </div>
        ))}
      </div>
    </section>
  )
}

function Workspace() {
  const [info, setInfo] = useState(null)
  const [online, setOnline] = useState(null)          // null | 'waking' | true | false
  const [infoError, setInfoError] = useState('')
  const [samples, setSamples] = useState([])
  const [data, setData] = useState(null)
  const [selected, setSelected] = useState(0)
  const [cellFilter, setCellFilter] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const resultsRef = useRef(null)

  const run = async (fn) => {
    setLoading(true)
    setError('')
    try {
      const res = await fn()
      const firstAbnormal = res.results.findIndex((r) => r.prediction !== 0)
      setData(res)
      setCellFilter(null)
      setSelected(res.num_beats > 1 && firstAbnormal >= 0 ? firstAbnormal : 0)
      setOnline(true)
      requestAnimationFrame(() => {
        if (window.innerWidth < 1024) resultsRef.current?.scrollIntoView({ behavior: 'smooth' })
      })
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let cancelled = false
    waitForBackend(() => !cancelled && setOnline('waking'))
      .then((i) => {
        if (cancelled) return
        setInfo(i)
        setOnline(true)
        getSamples().then(setSamples).catch(() => {})
        // Deep link, e.g. /dashboard?sample=sample_003_Ventricular_label2.csv
        const sample = new URLSearchParams(window.location.search).get('sample')
        if (sample) run(() => predictSample(sample))
      })
      .catch((e) => {
        if (cancelled) return
        setOnline(false)
        setInfoError(e.message)
      })
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Arrow keys step through beats
  useEffect(() => {
    if (!data || data.num_beats < 2) return
    const onKey = (e) => {
      if (e.target.closest('input, textarea, select')) return
      if (e.key === 'ArrowRight') setSelected((s) => Math.min(data.num_beats - 1, s + 1))
      else if (e.key === 'ArrowLeft') setSelected((s) => Math.max(0, s - 1))
      else return
      e.preventDefault()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [data])

  const beat = data?.results[selected]
  const multi = data && data.num_beats > 1

  const selectCell = (trueId, predId) => {
    setCellFilter([trueId, predId])
    const first = data.results.find((r) => r.true_label === trueId && r.prediction === predId)
    if (first) setSelected(first.index)
  }

  const statusLabel = { null: 'Connecting…', waking: 'Waking up server…', true: 'Model online', false: 'Backend offline' }[String(online)]

  return (
    <>
      <section className="hero">
        <div className={`status ${online === false ? 'off' : online === true ? 'on' : ''}`} style={{ marginBottom: 16 }}>
          <i />{statusLabel}
        </div>
        <h1>Detect arrhythmias from <span className="grad">ECG signals</span> in seconds</h1>
        <p>
          A Random Forest trained on the MIT-BIH Arrhythmia database classifies each heartbeat as Normal,
          Supraventricular, Ventricular, Fusion or Unknown.
        </p>
        {info && (
          <div className="hero-tags">
            <span>{info.n_estimators} trees</span>
            <span>{info.n_features} features</span>
            <span>{info.input_length}-sample beats @ {info.sampling_rate_hz} Hz</span>
            <span>5 AAMI classes</span>
          </div>
        )}
      </section>

      {online === false && <ErrorAlert title="Backend unavailable." message={infoError} />}

      <div className="layout">
        <aside>
          <UploadPanel samples={samples} loading={loading}
            onFile={(file) => run(() => predictFile(file))}
            onSample={(name) => run(() => predictSample(name))} />
        </aside>

        <div className="results" ref={resultsRef}>
          <ErrorAlert title="Analysis failed." message={error} onDismiss={() => setError('')} />

          {!data && !loading && <EmptyWorkspace />}
          {!data && loading && (
            <section className="card empty"><div className="spinner" /><p className="muted">Analyzing heartbeats…</p></section>
          )}

          {data && (
            <div className={`result-stack ${loading ? 'dim' : ''}`} key={data.filename + data.num_beats}>
              <div className="result-bar">
                <div>
                  <span className="eyebrow">Results for</span>
                  <h2 className="file-name">{data.filename}</h2>
                </div>
                <div className="result-actions">
                  <span className="badge">{multi ? 'Beat batch' : 'Single beat'}</span>
                  <button className="btn btn-ghost" onClick={() => exportCsv(data)}>Export CSV</button>
                </div>
              </div>

              {multi && <SummaryStats data={data} />}

              {beat && (
                <BeatInspector beat={beat} values={beat.values} importance={data.importance} total={data.num_beats}
                  onPrev={() => setSelected((s) => Math.max(0, s - 1))}
                  onNext={() => setSelected((s) => Math.min(data.num_beats - 1, s + 1))} />
              )}

              {multi && <Distribution counts={data.summary.counts} total={data.num_beats} />}
              {multi && data.summary.confusion_matrix && <LabelledConfusion data={data} onCellClick={selectCell} />}
              {multi && (
                <BeatTable results={data.results} selected={selected} onSelect={setSelected}
                  cellFilter={cellFilter} onClearCell={() => setCellFilter(null)} />
              )}
            </div>
          )}
        </div>
      </div>
    </>
  )
}

export default function DashboardPage() {
  return (
    <RequireAuth>
      <Workspace />
    </RequireAuth>
  )
}
