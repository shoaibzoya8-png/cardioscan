// Display metadata for the 5 AAMI heartbeat classes (ids match the model output).
// `color` follows the light/dark theme (CSS variable); `hex` is for chart libraries.
export const CLASSES = [
  { id: 0, code: 'N', name: 'Normal', short: 'Normal', color: 'var(--c-normal)', hex: '#10b981',
    description: 'Normal sinus beat, including bundle branch block and nodal escape beats.' },
  { id: 1, code: 'S', name: 'Supraventricular', short: 'Supra', color: 'var(--c-supra)', hex: '#f59e0b',
    description: 'Premature ectopic beat originating above the ventricles (atria or AV node).' },
  { id: 2, code: 'V', name: 'Ventricular', short: 'Ventr', color: 'var(--c-ventr)', hex: '#f43f5e',
    description: 'Premature ventricular contraction (PVC) originating in the ventricles.' },
  { id: 3, code: 'F', name: 'Fusion', short: 'Fusion', color: 'var(--c-fusion)', hex: '#8b5cf6',
    description: 'Fusion of a ventricular and a normal beat occurring simultaneously.' },
  { id: 4, code: 'Q', name: 'Unknown', short: 'Unknown', color: 'var(--c-unknown)', hex: '#64748b',
    description: 'Unclassifiable beat, including paced beats.' },
]

export const pct = (v, digits = 1) => `${(v * 100).toFixed(digits)}%`

export const reviewReason = (r) =>
  r.confidence < 0.7
    ? `Low confidence (${pct(r.confidence)})`
    : `Top two classes are close (margin ${pct(r.margin)})`
