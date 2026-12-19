// Reusable controlled input: label + input + error message. State lives in the parent form.
export default function FormInput({ label, name, type = 'text', value, onChange, onBlur, error, autoComplete, placeholder, hint }) {
  const id = `field-${name}`
  return (
    <div className={`form-field ${error ? 'invalid' : ''}`}>
      <label htmlFor={id}>{label}</label>
      <input id={id} name={name} type={type} value={value} onChange={onChange} onBlur={onBlur}
        autoComplete={autoComplete} placeholder={placeholder}
        aria-invalid={Boolean(error)} aria-describedby={error ? `${id}-error` : undefined} />
      {error ? <span id={`${id}-error`} className="field-error" role="alert">{error}</span>
        : hint ? <span className="field-hint">{hint}</span> : null}
    </div>
  )
}
