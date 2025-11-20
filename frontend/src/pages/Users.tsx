import { useEffect, useState } from 'react'
import { Box, Button, List, ListItem, ListItemText, Select, MenuItem, Stack, TextField, Typography, Alert, IconButton, Tooltip, Chip, Collapse } from '@mui/material'
import PersonOffIcon from '@mui/icons-material/PersonOff'
import PersonAddIcon from '@mui/icons-material/PersonAdd'
import LockResetIcon from '@mui/icons-material/LockReset'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import ExpandLessIcon from '@mui/icons-material/ExpandLess'
import api from '../api'
import { useNavigate } from 'react-router-dom'
import { Role } from '../types'

export default function Users() {
  const navigate = useNavigate()
  const [users, setUsers] = useState<any[]>([])
  const [roles, setRoles] = useState<Role[]>([])
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [newRole, setNewRole] = useState<string>('checker')
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  const [showDisabled, setShowDisabled] = useState(false)

  async function load() {
    const r = await api.get('/users')
    setUsers(r.data.items)
  }

  async function loadRoles() {
    try {
      const r = await api.get('/roles')
      setRoles(r.data.items)
    } catch (e) {
      console.error('Failed to load roles', e)
    }
  }

  async function setRole(id: string, role: string) {
    try {
      setError(''); setOk('')
      await api.post(`/users/${id}/role`, null, { params: { role } })
      await load()
      setOk('Role changed successfully')
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to set role')
    }
  }

  async function setActive(id: string, active: boolean) {
    await api.post(`/users/${id}/active`, null, { params: { active } })
    await load()
  }

  async function resetPassword(id: string) {
    const pwd = window.prompt('Enter new password')
    if (!pwd) return
    try {
      setError(''); setOk('')
      await api.post(`/users/${id}/reset-password`, { password: pwd })
      setOk('Password reset')
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to reset password')
    }
  }

  async function createUser() {
    // Validate email and password
    if (!email || !email.trim()) {
      setError('Email is required')
      return
    }
    if (!password || password.length < 6) {
      setError('Password must be at least 6 characters')
      return
    }
    
    try {
      setError(''); setOk('')
      await api.post('/users', { email, password, full_name: fullName, role: newRole })
      setEmail(''); setPassword(''); setFullName(''); setNewRole('checker')
      setOk('User created')
      await load()
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to create user')
    }
  }

  useEffect(() => { 
    load()
    loadRoles()
  }, [])

  // Separate active and disabled users - ensure users is an array
  const activeUsers = (users || []).filter(u => u.is_active)
  const disabledUsers = (users || []).filter(u => !u.is_active)

  return (
    <Box>
      <Typography variant="h6" sx={{ mb: 1 }}>Create User</Typography>
      <Button variant="text" onClick={() => navigate(-1)} sx={{ mb: 1 }}>Back</Button>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ mb: 2 }}>
        <TextField fullWidth size="medium" label="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <TextField fullWidth size="medium" label="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <TextField fullWidth size="medium" label="Full name" value={fullName} onChange={(e) => setFullName(e.target.value)} />
        <Select size="small" value={newRole} onChange={(e) => setNewRole(e.target.value as string)} sx={{ width: { xs: '100%', sm: 140 } }}>
          {(roles || []).map(role => (
            <MenuItem key={role.id} value={role.role_name}>
              {role.role_name}
            </MenuItem>
          ))}
        </Select>
        <Button variant="contained" onClick={createUser} disabled={!email.trim() || !password || password.length < 6}>Add</Button>
      </Stack>
      {error && <Alert severity="error" sx={{ mb: 1 }}>{error}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 1 }}>{ok}</Alert>}
      
      {/* Active Users Section */}
      <Typography variant="h6" sx={{ mt: 2, mb: 1 }}>Active Users ({activeUsers.length})</Typography>
      <List>
        {activeUsers.map(u => (
          <ListItem key={u.id}
            secondaryAction={
              <Stack direction="row" spacing={0.5} alignItems="center">
                <Select size="small" value={u.role} onChange={(e) => setRole(u.id, String(e.target.value))} sx={{ minWidth: 120 }}>
                  {(roles || []).map(role => (
                    <MenuItem key={role.id} value={role.role_name}>
                      {role.role_name}
                    </MenuItem>
                  ))}
                </Select>
                <Tooltip title="Disable">
                  <IconButton color="warning" onClick={() => setActive(u.id, false)}>
                    <PersonOffIcon />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Reset password">
                  <IconButton color="info" onClick={() => resetPassword(u.id)}>
                    <LockResetIcon />
                  </IconButton>
                </Tooltip>
              </Stack>
            }
          >
            <ListItemText
              primaryTypographyProps={{ sx: { wordBreak: 'break-word' } }}
              primary={
                <Stack direction="row" spacing={1} alignItems="center">
                  <span>{u.email}</span>
                  {u.custom_role && <Chip label="Custom" size="small" color="primary" />}
                </Stack>
              }
              secondary={u.full_name || ''}
            />
          </ListItem>
        ))}
      </List>

      {/* Disabled Users Section - Collapsible */}
      {disabledUsers.length > 0 && (
        <>
          <Button 
            onClick={() => setShowDisabled(!showDisabled)} 
            sx={{ mt: 2, mb: 1 }}
            startIcon={showDisabled ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          >
            Disabled Users ({disabledUsers.length})
          </Button>
          <Collapse in={showDisabled}>
            <List>
              {disabledUsers.map(u => (
                <ListItem key={u.id}
                  sx={{ bgcolor: 'action.hover' }}
                  secondaryAction={
                    <Stack direction="row" spacing={0.5} alignItems="center">
                      <Select size="small" value={u.role} onChange={(e) => setRole(u.id, String(e.target.value))} sx={{ minWidth: 120 }} disabled>
                        {(roles || []).map(role => (
                          <MenuItem key={role.id} value={role.role_name}>
                            {role.role_name}
                          </MenuItem>
                        ))}
                      </Select>
                      <Tooltip title="Enable">
                        <IconButton color="success" onClick={() => setActive(u.id, true)}>
                          <PersonAddIcon />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Reset password">
                        <IconButton color="info" onClick={() => resetPassword(u.id)}>
                          <LockResetIcon />
                        </IconButton>
                      </Tooltip>
                    </Stack>
                  }
                >
                  <ListItemText
                    primaryTypographyProps={{ sx: { wordBreak: 'break-word' } }}
                    primary={
                      <Stack direction="row" spacing={1} alignItems="center">
                        <span>{u.email}</span>
                        {u.custom_role && <Chip label="Custom" size="small" color="primary" />}
                      </Stack>
                    }
                    secondary={u.full_name || ''}
                  />
                </ListItem>
              ))}
            </List>
          </Collapse>
        </>
      )}
    </Box>
  )
}
