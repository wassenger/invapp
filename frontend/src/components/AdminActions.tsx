import { Stack, Button } from '@mui/material'

export default function AdminActions() {
  const apiBase = import.meta.env.VITE_API_BASE || ''
  return (
    <Stack direction="row" spacing={1}>
      <Button variant="outlined" onClick={() => window.open(`${apiBase}/bulk/template`, '_blank')}>Download Template</Button>
      <Button variant="outlined" onClick={() => window.open(`${apiBase}/bulk/export`, '_blank')}>Export XLSX</Button>
    </Stack>
  )
}
