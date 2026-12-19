'use client'
// METRICS VISUALIZATION - CSR. Needs the JWT, so it is fetched in the browser after login.
import MetricsView from '@/components/MetricsView'
import RequireAuth from '@/components/RequireAuth'

export default function MetricsPage() {
  return (
    <RequireAuth>
      <div className="page-single"><MetricsView /></div>
    </RequireAuth>
  )
}
