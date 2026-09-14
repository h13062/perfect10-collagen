import { useAuthedImage } from '../lib/useAuthedImage'
import { Card, ErrorNote, Spinner } from './ui'

/** Shared display for MyQrPage / RepQrPage - fetches the backend-rendered SVG
 * (never regenerated client-side) and offers it back as a download. */
export function QrCard({
  path,
  title,
  subtitle,
  downloadName,
}: {
  path: string
  title: string
  subtitle: string
  downloadName: string
}) {
  const { url, loading, error } = useAuthedImage(path)

  return (
    <div className="mx-auto max-w-md space-y-4 text-center">
      <div>
        <h1 className="text-xl font-semibold">{title}</h1>
        <p className="mt-1 text-sm text-content-secondary">{subtitle}</p>
      </div>

      <Card className="mx-auto flex max-w-xs flex-col items-center gap-4 p-6 sm:max-w-sm">
        {error ? (
          <ErrorNote message={error} />
        ) : loading || !url ? (
          <div className="flex h-64 w-64 items-center justify-center sm:h-80 sm:w-80">
            <Spinner />
          </div>
        ) : (
          <>
            <img src={url} alt={title} className="h-64 w-64 sm:h-80 sm:w-80" />
            <a href={url} download={downloadName} className="text-sm text-accent hover:underline">
              Download SVG
            </a>
          </>
        )}
      </Card>
    </div>
  )
}
