import { useEffect, useRef } from 'react'
import { Dialog, DialogTitle, DialogContent, DialogActions, Button, Box, useMediaQuery } from '@mui/material'

export default function CameraCapture({ open, onClose, onCapture, onError }: { open: boolean; onClose: () => void; onCapture: (file: File) => void; onError?: () => void }) {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const fullScreen = useMediaQuery('(max-width:600px)')

  useEffect(() => {
    async function start() {
      try {
        streamRef.current = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false })
        if (videoRef.current && streamRef.current) {
          videoRef.current.srcObject = streamRef.current
          await videoRef.current.play()
        }
      } catch (e) {
        console.warn('Camera start failed', e)
        if (onError) onError()
      }
    }
    if (open) start()
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(t => t.stop())
        streamRef.current = null
      }
    }
  }, [open])

  async function capture() {
    const video = videoRef.current
    if (!video) return
    const w = video.videoWidth || 640
    const h = video.videoHeight || 480
    const canvas = document.createElement('canvas')
    canvas.width = w
    canvas.height = h
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    ctx.drawImage(video, 0, 0, w, h)
    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], 'camera.jpg', { type: 'image/jpeg' })
        onCapture(file)
      }
    }, 'image/jpeg', 0.9)
  }

  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm" fullScreen={fullScreen}>
      <DialogTitle>Capture photo</DialogTitle>
      <DialogContent>
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <video ref={videoRef} style={{ width: '100%', maxHeight: 360, background: '#000' }} autoPlay playsInline muted />
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={capture}>Capture</Button>
      </DialogActions>
    </Dialog>
  )
}
