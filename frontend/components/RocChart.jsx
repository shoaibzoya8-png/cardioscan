'use client'
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CLASSES } from '@/lib/classes'

// ROC curves (one-vs-rest). `roc` comes from GET /metrics: { fpr: [...], curves: [{ id, auc, tpr: [...] }] }
export default function RocChart({ roc }) {
  const data = roc.fpr.map((x, i) => {
    const row = { fpr: x, chance: x }
    roc.curves.forEach((c) => { row[`c${c.id}`] = c.tpr[i] })
    return row
  })
  return (
    <div className="chart-box" role="img" aria-label="ROC curves for the five heartbeat classes">
      <ResponsiveContainer width="100%" height={340}>
        <LineChart data={data} margin={{ top: 4, right: 16, bottom: 22, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="fpr" type="number" domain={[0, 1]} tickCount={6} label={{ value: 'False positive rate', position: 'insideBottom', offset: -12 }} />
          <YAxis domain={[0, 1]} tickCount={6} label={{ value: 'True positive rate', angle: -90, position: 'insideLeft' }} />
          <Tooltip formatter={(v) => Number(v).toFixed(3)} labelFormatter={(v) => `FPR ${Number(v).toFixed(2)}`}
            contentStyle={{ background: 'var(--surface-2)', border: '1px solid var(--border-strong)', borderRadius: 10 }} />
          <Legend verticalAlign="top" height={62} wrapperStyle={{ paddingBottom: 10 }} />
          <Line dataKey="chance" name="Chance" stroke="#94a3b8" strokeDasharray="5 5" dot={false} legendType="plainline" isAnimationActive={false} />
          {roc.curves.map((c) => (
            <Line key={c.id} dataKey={`c${c.id}`} name={`${CLASSES[c.id].code} · AUC ${c.auc.toFixed(3)}`}
              stroke={CLASSES[c.id].hex} strokeWidth={2.2} dot={false} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
