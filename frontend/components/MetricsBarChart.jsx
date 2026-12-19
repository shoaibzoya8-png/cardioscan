'use client'
import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

const COLORS = ['#10b981', '#0ea5e9', '#f59e0b', '#8b5cf6']

// Bar chart of Accuracy and macro Precision / Recall / F1 (from GET /metrics)
export default function MetricsBarChart({ metrics }) {
  const data = [
    { name: 'Accuracy', value: metrics.accuracy },
    { name: 'Precision', value: metrics.macro_precision },
    { name: 'Recall', value: metrics.macro_recall },
    { name: 'F1', value: metrics.macro_f1 },
  ]
  return (
    <div className="chart-box" role="img" aria-label="Bar chart of accuracy, precision, recall and F1">
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data} margin={{ top: 22, right: 16, bottom: 4, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="name" />
          <YAxis domain={[0, 1]} tickCount={6} />
          <Tooltip formatter={(v) => `${(v * 100).toFixed(2)}%`} cursor={{ fillOpacity: 0.08 }}
            contentStyle={{ background: 'var(--surface-2)', border: '1px solid var(--border-strong)', borderRadius: 10 }} />
          <Bar dataKey="value" radius={[8, 8, 0, 0]}>
            {data.map((d, i) => <Cell key={d.name} fill={COLORS[i]} />)}
            <LabelList dataKey="value" position="top" formatter={(v) => `${(v * 100).toFixed(1)}%`} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
