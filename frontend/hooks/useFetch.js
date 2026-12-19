'use client'
// Custom hook: run an async API call on mount and expose { data, error, loading, reload }.
import { useCallback, useEffect, useState } from 'react'

export function useFetch(fn) {
  const [state, setState] = useState({ data: null, error: '', loading: true })

  const load = useCallback(() => {
    let cancelled = false
    setState((s) => ({ ...s, loading: true, error: '' }))
    fn()
      .then((data) => !cancelled && setState({ data, error: '', loading: false }))
      .catch((e) => !cancelled && setState({ data: null, error: e.message, loading: false }))
    return () => { cancelled = true }
  }, [fn])

  useEffect(() => load(), [load])

  return { ...state, reload: load }
}
