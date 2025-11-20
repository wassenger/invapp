import { useRef, useState } from 'react'
import { Box, Button, Stack, Typography, Paper, Divider, Alert } from '@mui/material'
import FileDownloadIcon from '@mui/icons-material/FileDownload'
import UploadIcon from '@mui/icons-material/Upload'
import EditIcon from '@mui/icons-material/Edit'
import GroupIcon from '@mui/icons-material/Group'
import AdminPanelSettingsIcon from '@mui/icons-material/AdminPanelSettings'
import DescriptionIcon from '@mui/icons-material/Description'
import ApiIcon from '@mui/icons-material/Api'
import { useNavigate } from 'react-router-dom'
import api from '../api'

export default function Admin() {
  const navigate = useNavigate()
  const [message, setMessage] = useState<string>('')
  const [error, setError] = useState<string>('')
  const appendInputRef = useRef<HTMLInputElement | null>(null)
  const editInputRef = useRef<HTMLInputElement | null>(null)

  async function exportAll() {
    try {
      const res = await api.get('/bulk/export', { responseType: 'blob' })
      const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'invapp_export.xlsx'
      a.click()
      window.URL.revokeObjectURL(url)
      setMessage('Export downloaded')
      setError('')
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Export failed')
    }
  }

  async function downloadTemplate() {
    try {
      const res = await api.get('/bulk/template', { responseType: 'blob' })
      const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'invapp_template.xlsx'
      a.click()
      window.URL.revokeObjectURL(url)
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Download template failed')
    }
  }

  async function importAppend(file: File) {
    const form = new FormData()
    form.append('file', file)
    try {
      const res = await api.post('/bulk/import/append', form)
      setMessage(`Append import: inserted ${res.data?.summary?.inserted ?? 0}, errors ${res.data?.summary?.errors ?? 0}`)
      setError('')
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Append import failed')
    }
  }

  async function importEdit(file: File) {
    const form = new FormData()
    form.append('file', file)
    try {
      const res = await api.post('/bulk/import/confirm-edit', form)
      setMessage(`Edit import: updated ${res.data?.summary?.updated ?? 0}, not found ${res.data?.summary?.not_found ?? 0}`)
      setError('')
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Edit import failed')
    }
  }

  return (
    <Box>
      <Button variant="text" onClick={() => navigate(-1)} sx={{ mb: 1 }}>Back</Button>

      {/* Admin section */}
      <Paper sx={{ p: 2 }}>
        <Typography variant="h5" sx={{ fontWeight: 700, mb: 2 }}>Admin Page</Typography>

        {/* All options aligned uniformly */}
        <Stack spacing={1.25} sx={{ maxWidth: 360 }}>
          {/* Manage Users and Roles: one color */}
          <Button fullWidth variant="contained" color="primary" startIcon={<GroupIcon />} onClick={() => navigate('/admin/users')}>
            Manage Users
          </Button>
          <Button fullWidth variant="contained" color="primary" startIcon={<AdminPanelSettingsIcon />} onClick={() => navigate('/admin/roles')}>
            Manage Roles
          </Button>

          {/* Export and Imports: one color (secondary) */}
          <Button fullWidth variant="contained" color="secondary" startIcon={<FileDownloadIcon />} onClick={exportAll}>
            Export XLSX
          </Button>
          <Button fullWidth variant="contained" color="secondary" startIcon={<UploadIcon />} onClick={() => appendInputRef.current?.click()}>
            Import for Append
          </Button>
          <Button fullWidth variant="contained" color="secondary" startIcon={<EditIcon />} onClick={() => editInputRef.current?.click()}>
            Import for Edit
          </Button>

          {/* Audit Log as the 3rd last item */}
          <Button fullWidth variant="contained" color="info" startIcon={<ApiIcon />} onClick={() => navigate('/admin/audit')}>
            Audit Log
          </Button>

          {/* Download Template & Open API Docs: one color (info) */}
          <Button fullWidth variant="contained" color="info" startIcon={<DescriptionIcon />} onClick={downloadTemplate}>
            Download Template
          </Button>
          <Button fullWidth variant="contained" color="info" startIcon={<ApiIcon />} onClick={() => window.open('/api/docs', '_blank')}>
            Open API Docs
          </Button>
        </Stack>

        {/* hidden inputs */}
        <input ref={appendInputRef} type="file" accept=".xlsx" style={{ display: 'none' }} onChange={(e) => { const f = e.target.files?.[0]; if (f) importAppend(f); if (appendInputRef.current) appendInputRef.current.value = '' }} />
        <input ref={editInputRef} type="file" accept=".xlsx" style={{ display: 'none' }} onChange={(e) => { const f = e.target.files?.[0]; if (f) importEdit(f); if (editInputRef.current) editInputRef.current.value = '' }} />
      </Paper>

      {(message || error) && (
        <Box sx={{ mt: 2 }}>
          {message && <Alert severity="success">{message}</Alert>}
          {error && <Alert severity="error" sx={{ mt: 1 }}>{error}</Alert>}
        </Box>
      )}
    </Box>
  )
}
