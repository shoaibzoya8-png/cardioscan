// Client-side form validation. Each function returns an error message, or '' when the value is fine.
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

export const validateEmail = (v) =>
  !v.trim() ? 'Email is required' : !EMAIL_RE.test(v.trim()) ? 'Enter a valid email address' : ''

export const validateName = (v) => (!v.trim() ? 'Name is required' : v.trim().length > 80 ? 'Name is too long' : '')

export function validatePassword(v) {
  if (!v) return 'Password is required'
  if (v.length < 8) return 'At least 8 characters'
  if (!/[a-z]/.test(v) || !/[A-Z]/.test(v) || !/\d/.test(v)) return 'Use an uppercase letter, a lowercase letter and a digit'
  return ''
}

export const validateConfirm = (pw, confirm) => (!confirm ? 'Please repeat the password' : pw !== confirm ? 'Passwords do not match' : '')

export const hasErrors = (errors) => Object.values(errors).some(Boolean)
