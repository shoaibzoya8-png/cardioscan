// Error state used for every API call.
export default function ErrorAlert({ title = 'Something went wrong.', message, onRetry, onDismiss }) {
  if (!message) return null
  return (
    <div className="alert" role="alert">
      <span><b>{title}</b> {message}</span>
      {onRetry && <button className="btn btn-ghost retry" onClick={onRetry}>Retry</button>}
      {onDismiss && <button onClick={onDismiss} aria-label="Dismiss">×</button>}
    </div>
  )
}
