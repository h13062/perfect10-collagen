import { NavLink } from 'react-router-dom'
import { ScanIcon } from './icons'

/**
 * The raised center "Scan" action on the mobile bottom nav bar - a floating
 * accent-colored circle that pokes up above the bar so it reads as the
 * primary action, not just a fifth tab. Rendered by <Layout> only below md:.
 */
export function ScanFab() {
  return (
    <NavLink
      to="/scan"
      aria-label="Scan a rep's QR code"
      className="absolute left-1/2 top-0 flex h-14 w-14 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-accent text-accent-contrast shadow-lg ring-4 ring-canvas transition-transform active:scale-95"
    >
      <ScanIcon className="h-6 w-6" />
    </NavLink>
  )
}
