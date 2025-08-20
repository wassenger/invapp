import { useEffect, useState } from 'react'
import { Box, Typography, Stack, TextField, Button, List, ListItem, ListItemText, Divider, Alert } from '@mui/material'
import api from '../api'

interface AuditItem {
  _id: string
  event_type: string
  product_id?: string
  user_id?: string
  timestamp?: string | { $date: string }
  before?: any
  after?: any
}

export default function AuditLog() {
  const [items, setItems] = useState<AuditItem[]>([])
  const [start, setStart] = useState('') // yyyy-MM-dd
  const [end, setEnd] = useState('')     // yyyy-MM-dd
  const [error, setError] = useState('')

  async function load() {
    try {
      setError('')
  const params: any = { limit: (start || end) ? 200 : 20 }
      // client-side validation and normalization to full-day bounds
      if (start && end && start > end) {
        setError('Start date must be before or equal to End date')
        return
      }
      if (start) params.start = `${start}T00:00:00Z`
      if (end) params.end = `${end}T23:59:59.999Z`
      const r = await api.get('/audit', { params })
      setItems(r.data.items || [])
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load audit logs')
    }
  }

  useEffect(() => { load() }, [])

  function tsToText(ts: any) {
    if (!ts) return ''
    const s = typeof ts === 'string' ? ts : ts?.$date
    try { return new Date(s).toLocaleString() } catch { return String(s) }
  }

  return (
    <Box>
      <Typography variant="h6" sx={{ mb: 1 }}>Audit Log</Typography>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ mb: 2 }}>
        <TextField type="date" label="Start" InputLabelProps={{ shrink: true }} value={start} onChange={(e) => setStart(e.target.value)} />
        <TextField type="date" label="End" InputLabelProps={{ shrink: true }} value={end} onChange={(e) => setEnd(e.target.value)} />
        <Button variant="contained" onClick={load}>Apply</Button>
      </Stack>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {(!items || items.length === 0) ? (
        <Alert severity="info">No logs found for the selected range.</Alert>
      ) : (
        <List>
          {(items || []).map(it => (
            <>
              <ListItem key={it._id} alignItems="flex-start">
                <ListItemText
                  primary={`${tsToText(it.timestamp)} — ${it.event_type}`}
                  primaryTypographyProps={{ component: 'div' }}
                  secondaryTypographyProps={{ component: 'div' }}
                  secondary={
                    <Box sx={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                      <strong>Product:</strong> {it.product_id || '-'} | <strong>User:</strong> {it.user_id || '-'}
                      <br />
                      <strong>Before:</strong>
                      <Box component="pre" sx={{ m: 0, p: 1, bgcolor: 'grey.100', borderRadius: 1, overflow: 'auto' }}>
                        {it.before ? JSON.stringify(it.before, null, 2) : '-'}
                      </Box>
                      <br />
                      <strong>After:</strong>
                      <Box component="pre" sx={{ m: 0, p: 1, bgcolor: 'grey.100', borderRadius: 1, overflow: 'auto' }}>
                        {it.after ? JSON.stringify(it.after, null, 2) : '-'}
                      </Box>
                    </Box>
                  }
                />
              </ListItem>
              <Divider component="li" />
            </>
          ))}
        </List>
      )}
    </Box>
  )
}
