import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import { apiGetOptional } from '../lib/api'
import { useResource } from '../lib/useResource'
import type { Profile } from '../types'
import { QrCard } from '../components/QrCard'
import { Button, EmptyState, ErrorNote, Spinner } from '../components/ui'

export function RepQrPage() {
  const { repId } = useParams<{ repId: string }>()

  const fetchRep = useCallback(
    () => apiGetOptional<Profile>(`/api/profiles/${repId}`),
    [repId],
  )
  const rep = useResource(fetchRep)

  if (rep.loading && !rep.data) return <Spinner />
  if (rep.error) return <ErrorNote message={rep.error} />
  if (!rep.data) {
    return (
      <EmptyState title="Rep not found." hint="They may have been removed." />
    )
  }

  return (
    <div className="space-y-4">
      <Link to="/team" className="text-sm text-accent hover:underline">
        &larr; Back to Team
      </Link>
      <QrCard
        path={`/api/profiles/${rep.data.id}/qr.svg`}
        title={`${rep.data.name}'s QR code`}
        subtitle="Have someone scan this code to log a sale for this rep."
        downloadName={`${rep.data.name.replace(/\s+/g, '-').toLowerCase()}-qr-code.svg`}
      />
      <div className="flex justify-center">
        <Button variant="secondary" onClick={() => window.print()}>
          Print
        </Button>
      </div>
    </div>
  )
}
