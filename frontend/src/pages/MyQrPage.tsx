import { QrCard } from '../components/QrCard'

export function MyQrPage() {
  return (
    <QrCard
      path="/api/profiles/me/qr.svg"
      title="My QR code"
      subtitle="Have someone scan this code to log a sale for you."
      downloadName="my-qr-code.svg"
    />
  )
}
