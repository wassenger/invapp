import { useEffect, useMemo, useState } from 'react'
import { Box, List, ListItem, ListItemText, ListItemButton, TextField, Stack, Alert } from '@mui/material'
import api from '../api'
import { useNavigate } from 'react-router-dom'

// using shared api instance

export default function Home() {
  const [q, setQ] = useState('')
  const [items, setItems] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()

  async function load(page = 1) {
    try {
      const r = await api.get(`/products`, { params: { page, page_size: 30 } })
      const arr = Array.isArray(r.data?.items) ? r.data.items : []
      setItems(arr)
      setError(null)
    } catch (e: any) {
      setError(e?.message || 'Failed to load products')
      setItems([])
    }
  }

  useEffect(() => { load() }, [])

  // Debounced instant search (>=3 characters)
  useEffect(() => {
    const handle = setTimeout(async () => {
      const term = q.trim()
      if (term.length < 3) {
        // reload default list when cleared/short
        load()
        return
      }
      try {
        // Use existing products endpoint with q; backend supports regex search in name and exact for sku/barcode
        const r = await api.get(`/products`, { params: { q: term, page_size: 10 } })
        const arr = Array.isArray(r.data?.items) ? r.data.items : []
        setItems(arr)
        setError(null)
      } catch (e: any) {
        setError(e?.message || 'Search failed')
      }
    }, 250)
    return () => clearTimeout(handle)
  }, [q])

  return (
    <Box>
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <TextField
          size="small"
          fullWidth
          placeholder="Type SKU or Barcode (min 3 chars)"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => { if (e.key==='Enter' && q.trim()) navigate(`/product/search/${encodeURIComponent(q.trim())}`)}}
          helperText={q.trim().length >= 3 ? 'Searching…' : 'Enter at least 3 characters'}
        />
      </Stack>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {!error && q.trim().length >= 3 && items.length === 0 && (
        <Alert severity="info" sx={{ mb: 2 }}>No items found</Alert>
      )}
      <List>
  {(items ?? []).map((it: any) => (
          <ListItem key={it._id} disablePadding alignItems="flex-start">
            <ListItemButton onClick={() => navigate(`/product/${it._id}`)} sx={{ py: 1 }}>
              <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 1, width: '100%' }}>
                <Box sx={{ flex: 1, minWidth: 0 }}>
                  <ListItemText
                    primary={<Box sx={{ fontWeight: 700, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{`${it.sku} • ${it.barcode}`}</Box>}
                    secondary={<Box sx={{ color: 'text.secondary' }}>{it.name}</Box>}
                    primaryTypographyProps={{ component: 'div' }}
                    secondaryTypographyProps={{ component: 'div' }}
                  />
                </Box>
                <Box sx={{ width: 72, height: 48, flex: '0 0 auto', bgcolor: 'grey.100', borderRadius: 1, overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  {it.image_url ? (
    <img src={it.image_url?.startsWith('/uploads/') ? `/api${it.image_url}` : it.image_url} alt={it.name} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                  ) : (
                    <Box sx={{ color: 'grey.400', fontSize: 12 }}>No image</Box>
                  )}
                </Box>
              </Box>
            </ListItemButton>
          </ListItem>
        ))}
      </List>
    </Box>
  )
}
