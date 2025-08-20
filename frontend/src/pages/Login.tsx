import { useEffect, useState } from 'react'
import { Box, Button, Stack, TextField, Typography, Alert, Snackbar } from '@mui/material'
import { useNavigate, useLocation } from 'react-router-dom'
import api from '../api'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string>('')
  const [okOpen, setOkOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as any)?.from || '/'

  async function login() {
    try {
      setError('')
      const params = new URLSearchParams()
      params.append('username', email)
      params.append('password', password)
      const r = await api.post('/auth/token', params, { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } })
      localStorage.setItem('token', r.data.access_token)
      try {
        const me = await api.get('/auth/me')
        if (me?.data?.role) localStorage.setItem('role', me.data.role)
      } catch {}
      setOkOpen(true)
      // Short delay then redirect to last page or home
      setTimeout(() => navigate(from), 600)
    } catch (e: any) {
      const msg = e?.response?.data?.detail || 'Login failed. Check your email/password.'
      setError(msg)
    }
  }

  return (
    <Box>
      <Typography variant="h6">Login</Typography>
      <Stack spacing={1} sx={{ mt: 1 }}>
        <TextField label="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <TextField label="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <Button variant="contained" onClick={login}>Login</Button>
        {error && <Alert severity="error">{error}</Alert>}
      </Stack>
      <Snackbar open={okOpen} onClose={() => setOkOpen(false)} message="Login successful" autoHideDuration={1200} anchorOrigin={{ vertical: 'top', horizontal: 'center' }} />
    </Box>
  )
}
