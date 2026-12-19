import Link from 'next/link'

export default function NotFound() {
  return (
    <section className="card empty">
      <h2>Page not found</h2>
      <p className="muted">That page does not exist.</p>
      <p style={{ marginTop: 16 }}><Link href="/" className="btn btn-primary">Back to home</Link></p>
    </section>
  )
}
