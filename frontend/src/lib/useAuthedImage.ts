import { useEffect, useState } from 'react'
import { ApiError, fetchBlob } from './api'

interface AuthedImageState {
  url: string | null
  loading: boolean
  error: string | null
}

/**
 * Loads an authenticated binary endpoint (e.g. a QR SVG) into a local
 * `blob:` object URL, since an <img>/<a> tag can't send an Authorization
 * header itself. Revokes the object URL on unmount / path change.
 */
export function useAuthedImage(path: string): AuthedImageState {
  const [url, setUrl] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let objectUrl: string | null = null
    let cancelled = false

    setLoading(true)
    setError(null)
    setUrl(null)

    fetchBlob(path)
      .then((blob) => {
        if (cancelled) return
        objectUrl = URL.createObjectURL(blob)
        setUrl(objectUrl)
      })
      .catch((err: unknown) => {
        if (cancelled) return
        setError(
          err instanceof ApiError || err instanceof Error ? err.message : 'Could not load image.',
        )
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [path])

  return { url, loading, error }
}
