import { useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Spinner } from '../components/ui'

/**
 * `/r/:repId` - the URL encoded inside a rep's QR code. Immediately forwards
 * to the Sales page with `rep_id` pre-filled. `replace: true` so the back
 * button doesn't bounce here. This route sits behind <ProtectedRoute>, so an
 * unauthenticated scan detours through /login first and lands back here
 * (state.from), then forwards on to /sales?rep_id=... same as a signed-in scan.
 */
export function RepRedirectPage() {
  const { repId } = useParams<{ repId: string }>()
  const navigate = useNavigate()

  useEffect(() => {
    navigate(`/sales?rep_id=${encodeURIComponent(repId ?? '')}`, { replace: true })
  }, [repId, navigate])

  return (
    <div className="grid min-h-dvh place-items-center bg-canvas">
      <Spinner />
    </div>
  )
}
