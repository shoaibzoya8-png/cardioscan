// Card wrapper for every chart on the metrics page.
export default function ChartCard({ title, subtitle, children }) {
  return (
    <section className="card chart-card">
      <div className="card-head">
        <h3>{title}</h3>
        {subtitle && <p className="muted small">{subtitle}</p>}
      </div>
      {children}
    </section>
  )
}
