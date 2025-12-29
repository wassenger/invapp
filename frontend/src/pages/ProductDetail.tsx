import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Box, Stack, TextField, Button, Typography, Alert, MenuItem, IconButton, Snackbar, SvgIcon, Dialog, DialogTitle, DialogContent, DialogContentText, DialogActions } from '@mui/material'
import CameraAltIcon from '@mui/icons-material/CameraAlt'
import PhotoLibraryIcon from '@mui/icons-material/PhotoLibrary'
import DeleteIcon from '@mui/icons-material/Delete'
import CameraCapture from '../components/CameraCapture'
import api from '../api'

export default function ProductDetail() {
  const params = useParams()
  const navigate = useNavigate()
  const [item, setItem] = useState<any | null>(null)
  const [edit, setEdit] = useState<any>({})
  const [error, setError] = useState<string>('')
  const [role, setRole] = useState<string>(localStorage.getItem('role') || 'checker')
  const [permissions, setPermissions] = useState<any>({})
  const [savedOpen, setSavedOpen] = useState(false)
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)

  // Simple inline barcode icon for broad compatibility
  function BarcodeIcon(props: any) {
    return (
      <SvgIcon {...props} viewBox="0 0 24 24">
        <rect x="2" y="4" width="2" height="16" />
        <rect x="6" y="4" width="1" height="16" />
        <rect x="8" y="4" width="2" height="16" />
        <rect x="12" y="4" width="1" height="16" />
        <rect x="14" y="4" width="2" height="16" />
        <rect x="18" y="4" width="1" height="16" />
        <rect x="20" y="4" width="2" height="16" />
      </SvgIcon>
    )
  }

  async function load() {
    try {
      // fetch role and permissions
      try {
        const me = await api.get('/auth/me')
        const r = me.data?.role || 'checker'
        const p = me.data?.permissions || {}
        setRole(r)
        setPermissions(p)
        localStorage.setItem('role', r)
      } catch {}
      if (params.id) {
        const r = await api.get(`/products/${params.id}`)
        setItem(r.data)
        setEdit({ name: r.data.name, price: r.data.price, location: r.data.location, description: r.data.description, status: r.data.status, image_url: r.data.image_url, sku: r.data.sku, barcode: r.data.barcode })
      } else if (params.q) {
        try {
          const r = await api.get(`/products/search`, { params: { q: params.q } })
          setItem(r.data)
          setEdit({ name: r.data.name, price: r.data.price, location: r.data.location, description: r.data.description, status: r.data.status, image_url: r.data.image_url, sku: r.data.sku, barcode: r.data.barcode })
        } catch (e: any) {
          if (e?.response?.status === 404) {
            setError(`No product found for scanned code: ${params.q}`)
          } else if (e?.response?.status === 401) {
            setError('Unauthorized. Please login.')
          } else {
            setError(e?.message || 'Failed to load')
          }
          return
        }
      }
      setError('')
    } catch (e: any) {
      const msg = e?.response?.status === 401 ? 'Unauthorized. Please login.' : (e?.message || 'Failed to load')
      setError(msg)
    }
  }
  useEffect(() => { load() }, [params.id, params.q])

  async function save() {
    if (!item) return
    setError('') // Clear any previous errors
    try {
      const r = await api.put(`/products/${item._id}`, edit)
      setItem(r.data)
      // Update edit state with saved values including sku and barcode
      setEdit({ name: r.data.name, price: r.data.price, location: r.data.location, description: r.data.description, status: r.data.status, image_url: r.data.image_url, sku: r.data.sku, barcode: r.data.barcode })
      setSavedOpen(true)
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to save')
    }
  }

  async function confirmDelete() {
    if (!item) return
    try {
      await api.delete(`/products/${item._id}`)
      setDeleteDialogOpen(false)
      navigate(-1)
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to delete')
      setDeleteDialogOpen(false)
    }
  }

  async function uploadImage(file: File) {
    const form = new FormData()
  // Build a safe filename from sku+barcode
  const base = `${(item?.sku||'').toString()}_${(item?.barcode||'').toString()}`
  const safe = base.replace(/[^a-zA-Z0-9._-]+/g, '_').replace(/^_+|_+$/g, '') || 'image'
  // Preserve original extension if possible
  const ext = (file.name.split('.').pop() || 'jpg').toLowerCase()
  const stamp = Date.now()
  const named = new File([file], `${safe}-${stamp}.${ext}`, { type: file.type || 'image/jpeg' })
  form.append('file', named)
    const res = await api.post('/images', form)
    const url = res.data?.url
    if (url) {
      setEdit({ ...edit, image_url: url })
    }
  }
  // Resolve backend-served image URLs through Vite proxy in dev
  function resolveImageUrl(url?: string) {
    if (!url) return ''
    if (url.startsWith('/uploads/')) return `/api${url}`
    return url
  }
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const cameraInputRef = useRef<HTMLInputElement | null>(null)
  const [camOpen, setCamOpen] = useState(false)
  function openFilePicker() { fileInputRef.current?.click() }
  function openCameraCapture() { setCamOpen(true) }

  // Check if user has any field edit permissions (excluding upload_image which is for images only)
  // Note: This logic explicitly lists permissions to ensure maintainability as new permissions are added
  const canEdit = permissions.name || permissions.price || permissions.location || 
                  permissions.description || permissions.status || permissions.image_url || 
                  permissions.sku_barcode

  if (!item) return (
    <Box>
      <Button variant="text" onClick={() => navigate(-1)} sx={{ mb: 1 }}>Back</Button>
      {error ? <Alert severity="error">{error}</Alert> : <Typography>Loading...</Typography>}
    </Box>
  )

  return (
    <Box>
      <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 1 }}>
        <Button variant="text" onClick={() => navigate(-1)}>Back</Button>
        <Box>
          {role === 'admin' && (
            <IconButton color="error" aria-label="delete product" onClick={() => setDeleteDialogOpen(true)} sx={{ mr: 1 }}>
              <DeleteIcon />
            </IconButton>
          )}
          <IconButton color="primary" aria-label="select from device" onClick={openFilePicker} sx={{ mr: 0.5 }} disabled={!permissions.upload_image}>
            <PhotoLibraryIcon />
          </IconButton>
          <IconButton color="primary" aria-label="open camera" onClick={openCameraCapture} sx={{ mr: 1 }} disabled={!permissions.upload_image}>
            <CameraAltIcon />
          </IconButton>
          <Button variant="contained" onClick={save} disabled={!canEdit}>Save</Button>
        </Box>
      </Stack>
      {/* Row for SKU (left) and Barcode (right) - now editable for admin */}
      {permissions.sku_barcode ? (
        <Stack direction="row" spacing={1} sx={{ mb: 1 }}>
          <TextField 
            label="SKU (Product Code)" 
            value={edit.sku || ''} 
            onChange={(e) => setEdit({ ...edit, sku: e.target.value })} 
            size="small"
            fullWidth
          />
          <TextField 
            label="Barcode" 
            value={edit.barcode || ''} 
            onChange={(e) => setEdit({ ...edit, barcode: e.target.value })} 
            size="small"
            fullWidth
          />
        </Stack>
      ) : (
        <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 1 }}>
          <Typography variant="body2" color="text.secondary">{item.sku}</Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, color: 'text.secondary' }}>
            <BarcodeIcon fontSize="small" />
            <Typography variant="body2" color="text.secondary">{item.barcode}</Typography>
          </Box>
        </Stack>
      )}
      <Box sx={{ width: '100%', height: 192, bgcolor: 'grey.100', borderRadius: 1, overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', mb: 0.5 }}>
        {item.image_url || edit.image_url ? (
          <img src={resolveImageUrl(edit.image_url || item.image_url)} alt={item.name} style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }} />
        ) : (
          <Typography variant="body2" color="text.secondary">No image</Typography>
        )}
      </Box>
      {/* Hidden inputs for gallery and camera capture */}
      <input
        ref={fileInputRef}
        type="file"
        accept="image/*,image/jpeg,image/png"
        style={{ display: 'none' }}
        onChange={(e) => { const f = e.target.files?.[0]; if (f) uploadImage(f); (e.target as HTMLInputElement).value = '' }}
      />
      <input
        ref={cameraInputRef}
        type="file"
        accept="image/*;capture=camera,image/jpeg,image/png"
        capture="environment"
        style={{ display: 'none' }}
        onChange={(e) => { const f = e.target.files?.[0]; if (f) uploadImage(f); (e.target as HTMLInputElement).value = '' }}
      />
      {error && <Alert severity="error" sx={{ mb: 1 }}>{error}</Alert>}
      <Stack spacing={1}>
        <TextField label="Name" value={edit.name || ''} multiline minRows={2} onChange={(e) => setEdit({ ...edit, name: e.target.value })} disabled={!permissions.name} />
        <TextField label="Price" type="number" value={edit.price ?? 0} onChange={(e) => setEdit({ ...edit, price: parseFloat(e.target.value) })} disabled={!permissions.price} />
        <TextField label="Location" value={edit.location || ''} onChange={(e) => setEdit({ ...edit, location: e.target.value })} disabled={!permissions.location} />
        <TextField label="Description" value={edit.description || ''} multiline minRows={2} onChange={(e) => setEdit({ ...edit, description: e.target.value })} disabled={!permissions.description} />
        {/* Always show Status field, but disable if no permission */}
        <TextField label="Status" select value={edit.status || 'active'} onChange={(e) => setEdit({ ...edit, status: e.target.value })} disabled={!permissions.status}>
          <MenuItem value="active">active</MenuItem>
          <MenuItem value="inactive">inactive</MenuItem>
          <MenuItem value="disabled">disabled</MenuItem>
        </TextField>
        {/* Always show Image URL field, but disable if no image_url or upload_image permission */}
        <TextField label="Image URL" value={edit.image_url || ''} onChange={(e) => setEdit({ ...edit, image_url: e.target.value })} helperText="External URL is kept as-is" disabled={!permissions.image_url && !permissions.upload_image} />
      </Stack>
  <CameraCapture open={camOpen} onClose={() => setCamOpen(false)} onError={() => { setCamOpen(false); cameraInputRef.current?.click() }} onCapture={(f) => { setCamOpen(false); uploadImage(f) }} />
      <Snackbar
        open={savedOpen}
        onClose={() => setSavedOpen(false)}
        autoHideDuration={2000}
        message="Item saved"
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      />
      {/* Delete confirmation dialog */}
      <Dialog open={deleteDialogOpen} onClose={() => setDeleteDialogOpen(false)}>
        <DialogTitle>Delete Product</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to delete this product? This action cannot be undone.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteDialogOpen(false)}>Cancel</Button>
          <Button onClick={confirmDelete} color="error" variant="contained">Delete</Button>
        </DialogActions>
      </Dialog>
    </Box>
  )
}
