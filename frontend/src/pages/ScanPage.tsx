import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { startScanner } from '../lib/camera'
import { parseScannedText } from '../lib/scan'
import { Button } from '../components/ui'

export function ScanPage() {
  const videoRef = useRef<HTMLVideoElement>(null)
  const navigate = useNavigate()
  const [cameraError, setCameraError] = useState<string | null>(null)
  const [invalidCode, setInvalidCode] = useState(false)
  const decodedRef = useRef(false) // guard against a second frame firing mid-navigation

  useEffect(() => {
    let stop: (() => void) | null = null
    let cancelled = false

    startScanner(videoRef.current!, (text) => {
      if (decodedRef.current || cancelled) return
      const parsed = parseScannedText(text)
      if (parsed) {
        decodedRef.current = true
        navigate(`/sales?rep_id=${encodeURIComponent(parsed.repId)}`)
      } else {
        setInvalidCode(true)
      }
    })
      .then((stopFn) => {
        if (cancelled) stopFn()
        else stop = stopFn
      })
      .catch((err: unknown) => {
        if (cancelled) return
        const name = err instanceof Error ? err.name : ''
        setCameraError(
          name === 'NotAllowedError'
            ? 'Camera access was denied. Allow camera access for this site and try again.'
            : name === 'NotFoundError'
              ? 'No camera was found on this device.'
              : 'Could not start the camera on this device.',
        )
      })

    return () => {
      cancelled = true
      stop?.()
    }
  }, [navigate])

  useEffect(() => {
    if (!invalidCode) return
    const t = setTimeout(() => setInvalidCode(false), 2500)
    return () => clearTimeout(t)
  }, [invalidCode])

  if (cameraError) {
    return (
      <div className="grid min-h-dvh place-items-center bg-canvas px-6 text-center">
        <div className="max-w-sm space-y-4">
          <p className="text-content-secondary">{cameraError}</p>
          <Button onClick={() => navigate('/dashboard')}>Back to Dashboard</Button>
        </div>
      </div>
    )
  }

  return (
    <div className="fixed inset-0 z-50 bg-black">
      {/* eslint-disable-next-line jsx-a11y/media-has-caption */}
      <video ref={videoRef} playsInline muted className="h-full w-full object-cover" />

      <div className="pointer-events-none absolute inset-0 grid place-items-center">
        <div className="h-64 w-64 max-w-[70vw] rounded-2xl border-4 border-white/80" />
      </div>

      <div className="absolute inset-x-0 top-0 flex items-center justify-between gap-3 p-4 pt-[max(1rem,env(safe-area-inset-top))]">
        <p className="rounded-full bg-black/60 px-3 py-1.5 text-sm text-white">
          Point the camera at a rep&rsquo;s QR code
        </p>
        <button
          onClick={() => navigate('/dashboard')}
          aria-label="Close scanner"
          className="flex h-11 w-11 items-center justify-center rounded-full bg-black/60 text-lg text-white"
        >
          ✕
        </button>
      </div>

      {invalidCode && (
        <div className="absolute inset-x-0 bottom-10 flex justify-center px-4 pb-[env(safe-area-inset-bottom)]">
          <p className="rounded-lg bg-danger px-4 py-2 text-sm text-white shadow-lg">
            Not a valid CRM code &mdash; try scanning a rep&rsquo;s QR.
          </p>
        </div>
      )}
    </div>
  )
}
