// Empty state: nothing to show yet.
export default function EmptyState({ title, children }) {
  return (
    <section className="card empty">
      <h2>{title}</h2>
      {children && <p className="muted">{children}</p>}
    </section>
  )
}
