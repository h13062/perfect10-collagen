// Minimal ambient types for the experimental BarcodeDetector API (Chromium,
// iOS 17+ Safari). Not yet in TypeScript's bundled DOM lib. Feature-detected
// at runtime via `'BarcodeDetector' in window` - see lib/camera.ts.
export {}

declare global {
  interface BarcodeDetectorOptions {
    formats?: string[]
  }

  interface DetectedBarcode {
    rawValue: string
    format: string
  }

  class BarcodeDetector {
    constructor(options?: BarcodeDetectorOptions)
    detect(
      source: HTMLVideoElement | HTMLImageElement | HTMLCanvasElement,
    ): Promise<DetectedBarcode[]>
  }

  interface Window {
    BarcodeDetector?: typeof BarcodeDetector
  }
}
