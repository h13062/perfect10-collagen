import { useCallback, useEffect, useState } from 'react'
import { ApiError } from './api'

interface ResourceState<T> {
  data: T | null
  loading: boolean
  error: string | null
  reload: () => void
}

/**
 * Runs `fetcher` on mount and whenever it changes. Pass a `useCallback`-wrapped
 * fetcher so its identity is stable except when its inputs (e.g. filters) change.
 */
export function useResource<T>(fetcher: () => Promise<T>): ResourceState<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const run = useCallback(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    fetcher()
      .then((result) => {
        if (!cancelled) setData(result)
      })
      .catch((err: unknown) => {
        if (cancelled) return
        const message =
          err instanceof ApiError || err instanceof Error
            ? err.message
            : 'Something went wrong'
        setError(message)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [fetcher])

  useEffect(() => run(), [run])

  return { data, loading, error, reload: run }
}
