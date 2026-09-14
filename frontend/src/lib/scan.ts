// Interprets decoded QR text. Only a rep-attribution link is recognized -
// everything else (including URLs into this same app that aren't `/r/...`) is
// rejected so a stray QR code can't be mistaken for a valid rep scan.

export interface ScannedRep {
  type: 'rep'
  repId: string
}

// Seeded ids are UUID-shaped, but new ones are also acceptable as long as
// they're a single non-empty path segment worth of ordinary id characters.
const ID_SHAPE = /^[A-Za-z0-9_-]{1,64}$/

export function parseScannedText(text: string): ScannedRep | null {
  const trimmed = text.trim()
  if (!trimmed) return null

  let pathname: string
  if (/^https?:\/\//i.test(trimmed)) {
    try {
      pathname = new URL(trimmed).pathname
    } catch {
      return null
    }
  } else if (trimmed.startsWith('/')) {
    pathname = trimmed
  } else {
    return null
  }

  const match = pathname.match(/^\/r\/([^/]+)\/?$/)
  if (!match) return null

  let repId: string
  try {
    repId = decodeURIComponent(match[1])
  } catch {
    return null
  }
  if (!ID_SHAPE.test(repId)) return null

  return { type: 'rep', repId }
}
