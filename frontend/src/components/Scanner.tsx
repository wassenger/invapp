import { useEffect, useRef, useState } from 'react'
import { Box, Button, Typography } from '@mui/material'

// Scanner supporting EAN-13, CODE-128, and QR codes. Stops camera on unmount/result.
export default function Scanner({ onResult }: { onResult: (code: string) => void }) {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const rafRef = useRef<number | null>(null)
  const detectorRef = useRef<any>(null)
  const [supported, setSupported] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)

  function stopCamera() {
    try {
      if (rafRef.current) {
        cancelAnimationFrame(rafRef.current)
        rafRef.current = null
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(t => t.stop())
        streamRef.current = null
      }
      if (videoRef.current) {
        try { videoRef.current.pause() } catch {}
        // @ts-ignore
        videoRef.current.srcObject = null
      }
    } catch {}
  }

  useEffect(() => {
    async function init() {
      // @ts-ignore
      const hasDetector = 'BarcodeDetector' in window
      setSupported(hasDetector)
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' } },
          audio: false,
        })
        streamRef.current = stream
        if (videoRef.current) {
          // @ts-ignore
          videoRef.current.srcObject = stream
          await videoRef.current.play().catch(() => {})
        }
        // Prepare detector once with required formats
        if (hasDetector) {
          // @ts-ignore
          detectorRef.current = new window.BarcodeDetector({ formats: ['ean_13','code_128','qr_code'] })
        }
      } catch (e: any) {
        setError('Camera access denied; use manual input.')
      }
    }
    // Patch history to detect SPA navigations and stop camera
    const origPush = history.pushState
    const origReplace = history.replaceState
    function dispatchNavEvent() {
      window.dispatchEvent(new Event('invapp:navigate'))
    }
    // @ts-ignore
    history.pushState = function (...args) {
      const ret = origPush.apply(this, args as any)
      dispatchNavEvent()
      return ret
    }
    // @ts-ignore
    history.replaceState = function (...args) {
      const ret = origReplace.apply(this, args as any)
      dispatchNavEvent()
      return ret
    }
    const onNav = () => stopCamera()
    const onPop = () => stopCamera()
    const onVis = () => { if (document.hidden) stopCamera() }
    window.addEventListener('invapp:navigate', onNav)
    window.addEventListener('popstate', onPop)
    document.addEventListener('visibilitychange', onVis)

    init()
    return () => {
      window.removeEventListener('invapp:navigate', onNav)
      window.removeEventListener('popstate', onPop)
      document.removeEventListener('visibilitychange', onVis)
      // restore history
      history.pushState = origPush
      history.replaceState = origReplace
      stopCamera()
    }
  }, [])

  useEffect(() => {
    async function tick() {
      try {
        if (detectorRef.current && videoRef.current && videoRef.current.readyState >= 2) {
          const v = videoRef.current
          const w = v.videoWidth || 640
          const h = v.videoHeight || 480
          const canvas = document.createElement('canvas')
          canvas.width = w
          canvas.height = h
          const ctx = canvas.getContext('2d')!
          ctx.drawImage(v, 0, 0, w, h)
          const res = await detectorRef.current.detect(canvas)
          if (res && res[0]?.rawValue) {
            const code = res[0].rawValue as string
            stopCamera()
            onResult(code)
            return
          }
        }
      } catch {
        // ignore
      }
      rafRef.current = requestAnimationFrame(tick)
    }
    rafRef.current = requestAnimationFrame(tick)
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
  }, [onResult])

  return (
    <Box>
      <video ref={videoRef} autoPlay playsInline muted style={{ width: '100%', height: 'auto' }} />
      {error && <Typography color="error" sx={{ mt: 1 }}>{error}</Typography>}
      <Button fullWidth variant="outlined" sx={{ mt: 1 }} onClick={() => {
        const code = prompt('Enter barcode/SKU/QR')
        if (code) onResult(code)
      }}>Manual Input</Button>
    </Box>
  )
}
