// Loading state used for every API call.
export default function Loader({ message = 'Loading…' }) {
  return (
    <section className="card empty" role="status" aria-live="polite">
      <div className="spinner" />
      <p className="muted">{message}</p>
    </section>
  )
}
