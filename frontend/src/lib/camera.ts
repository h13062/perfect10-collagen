// Thin camera-scanning wrapper. Prefers the native BarcodeDetector API where
// available (iOS 17+ Safari, current Chromium) and falls back to @zxing/browser
// everywhere else. Both paths open the rear camera and report every decoded
// frame's raw text to `onDecode` - it's up to the caller to make sense of it
// (see lib/scan.ts) and to keep scanning or stop.

import { BrowserQRCodeReader } from '@zxing/browser'

export type StopScanner = () => void

const REAR_CAMERA: MediaStreamConstraints = {
  video: { facingMode: 'environment' },
  audio: false,
}

/** Starts scanning `videoEl` for a QR code. Returns a function that stops the
 * camera stream - always call it on unmount / navigation away. */
export async function startScanner(
  videoEl: HTMLVideoElement,
  onDecode: (text: string) => void,
): Promise<StopScanner> {
  if (window.BarcodeDetector) {
    return startWithBarcodeDetector(videoEl, onDecode, window.BarcodeDetector)
  }
  return startWithZXing(videoEl, onDecode)
}

async function startWithBarcodeDetector(
  videoEl: HTMLVideoElement,
  onDecode: (text: string) => void,
  Detector: typeof BarcodeDetector,
): Promise<StopScanner> {
  const detector = new Detector({ formats: ['qr_code'] })
  const stream = await navigator.mediaDevices.getUserMedia(REAR_CAMERA)
  videoEl.srcObject = stream
  await videoEl.play()

  let stopped = false
  let frame = 0

  const tick = () => {
    if (stopped) return
    detector
      .detect(videoEl)
      .then((codes) => {
        const value = codes[0]?.rawValue
        if (value) onDecode(value)
      })
      .catch(() => {
        // Transient decode failures are routine between frames - keep going.
      })
      .finally(() => {
        if (!stopped) frame = requestAnimationFrame(tick)
      })
  }
  frame = requestAnimationFrame(tick)

  return () => {
    stopped = true
    cancelAnimationFrame(frame)
    stream.getTracks().forEach((track) => track.stop())
    videoEl.srcObject = null
  }
}

async function startWithZXing(
  videoEl: HTMLVideoElement,
  onDecode: (text: string) => void,
): Promise<StopScanner> {
  const reader = new BrowserQRCodeReader()
  const controls = await reader.decodeFromConstraints(REAR_CAMERA, videoEl, (result) => {
    const text = result?.getText()
    if (text) onDecode(text)
  })
  return () => controls.stop()
}
