import { useEffect, useState } from 'react'
import { 
  Box, Button, List, ListItem, ListItemText, Stack, TextField, 
  Typography, Alert, IconButton, Tooltip, Dialog, DialogTitle, 
  DialogContent, DialogActions, FormGroup, FormControlLabel, 
  Checkbox, Chip
} from '@mui/material'
import EditIcon from '@mui/icons-material/Edit'
import DeleteIcon from '@mui/icons-material/Delete'
import AddIcon from '@mui/icons-material/Add'
import api from '../api'
import { useNavigate } from 'react-router-dom'
import { Role, FieldPermissions } from '../types'

export default function Roles() {
  const navigate = useNavigate()
  const [roles, setRoles] = useState<Role[]>([])
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  
  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editingRole, setEditingRole] = useState<Role | null>(null)
  const [roleName, setRoleName] = useState('')
  const [description, setDescription] = useState('')
  const [permissions, setPermissions] = useState<FieldPermissions>({
    name: false,
    price: false,
    location: false,
    description: false,
    status: false,
    image_url: false,
    upload_image: false,
  })

  async function load() {
    try {
      const r = await api.get('/roles')
      setRoles(r.data.items)
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load roles')
    }
  }

  async function deleteRole(id: string) {
    if (!window.confirm('Delete this role? Users with this role must be reassigned first.')) return
    try {
      setError(''); setOk('')
      await api.delete(`/roles/${id}`)
      setOk('Role deleted')
      await load()
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to delete role')
    }
  }

  function openCreateDialog() {
    setEditingRole(null)
    setRoleName('')
    setDescription('')
    setPermissions({
      name: false,
      price: false,
      location: false,
      description: false,
      status: false,
      image_url: false,
      upload_image: false,
    })
    setDialogOpen(true)
  }

  function openEditDialog(role: Role) {
    setEditingRole(role)
    setRoleName(role.role_name)
    setDescription(role.description || '')
    setPermissions(role.permissions)
    setDialogOpen(true)
  }

  async function saveRole() {
    try {
      setError(''); setOk('')
      const data = {
        role_name: roleName,
        description: description,
        permissions: permissions,
      }
      
      if (editingRole) {
        await api.put(`/roles/${editingRole.id}`, data)
        setOk('Role updated')
      } else {
        await api.post('/roles', data)
        setOk('Role created')
      }
      
      setDialogOpen(false)
      await load()
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to save role')
    }
  }

  // Helper function to handle the merged image permission checkbox.
  // Both image_url and upload_image fields work together for backward compatibility.
  // When checked: sets BOTH fields to true. When unchecked: sets both to false.
  // When loading: checkbox is checked if EITHER field is true.
  function handleImagePermissionChange(value: boolean) {
    setPermissions({ ...permissions, image_url: value, upload_image: value })
  }

  function handlePermissionChange(field: keyof FieldPermissions, value: boolean) {
    setPermissions({ ...permissions, [field]: value })
  }

  useEffect(() => { load() }, [])

  return (
    <Box>
      <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 2 }}>
        <Typography variant="h6">Roles & Permissions</Typography>
        <Stack direction="row" spacing={1}>
          <Button variant="text" onClick={() => navigate(-1)}>Back</Button>
          <Button variant="contained" startIcon={<AddIcon />} onClick={openCreateDialog}>
            Create Role
          </Button>
        </Stack>
      </Stack>
      
      {error && <Alert severity="error" sx={{ mb: 1 }}>{error}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 1 }}>{ok}</Alert>}
      
      <List>
        {roles.map(role => (
          <ListItem 
            key={role.id}
            sx={{ 
              border: 1, 
              borderColor: 'divider', 
              borderRadius: 1, 
              mb: 1,
              bgcolor: role.built_in ? 'action.hover' : 'background.paper'
            }}
            secondaryAction={
              !role.built_in && (
                <Stack direction="row" spacing={0.5}>
                  <Tooltip title="Edit">
                    <IconButton color="primary" onClick={() => openEditDialog(role)}>
                      <EditIcon />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Delete">
                    <IconButton color="error" onClick={() => deleteRole(role.id)}>
                      <DeleteIcon />
                    </IconButton>
                  </Tooltip>
                </Stack>
              )
            }
          >
            <ListItemText
              primary={
                <Stack direction="row" spacing={1} alignItems="center">
                  <Typography variant="subtitle1" fontWeight={role.built_in ? 600 : 500}>
                    {role.role_name}
                  </Typography>
                  {role.built_in && <Chip label="Built-in" size="small" color="default" />}
                </Stack>
              }
              secondary={
                <Box>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                    {role.description || 'No description'}
                  </Typography>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {Object.entries(role.permissions).map(([field, allowed]) => 
                      allowed && (
                        <Chip 
                          key={field} 
                          label={field.replace('_', ' ')} 
                          size="small" 
                          variant="outlined"
                          color="primary"
                        />
                      )
                    )}
                  </Box>
                </Box>
              }
            />
          </ListItem>
        ))}
      </List>

      {/* Create/Edit Dialog */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>{editingRole ? 'Edit Role' : 'Create New Role'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              label="Role Name"
              value={roleName}
              onChange={(e) => setRoleName(e.target.value)}
              fullWidth
              required
              helperText="Alphanumeric and underscores only (e.g., ImageUploader)"
              disabled={editingRole?.built_in}
            />
            <TextField
              label="Description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              fullWidth
              multiline
              rows={2}
            />
            <Typography variant="subtitle2" sx={{ mt: 2 }}>Field Permissions</Typography>
            <FormGroup>
              <FormControlLabel
                control={
                  <Checkbox 
                    checked={permissions.name} 
                    onChange={(e) => handlePermissionChange('name', e.target.checked)}
                  />
                }
                label="Edit Name"
              />
              <FormControlLabel
                control={
                  <Checkbox 
                    checked={permissions.price} 
                    onChange={(e) => handlePermissionChange('price', e.target.checked)}
                  />
                }
                label="Edit Price"
              />
              <FormControlLabel
                control={
                  <Checkbox 
                    checked={permissions.location} 
                    onChange={(e) => handlePermissionChange('location', e.target.checked)}
                  />
                }
                label="Edit Location"
              />
              <FormControlLabel
                control={
                  <Checkbox 
                    checked={permissions.description} 
                    onChange={(e) => handlePermissionChange('description', e.target.checked)}
                  />
                }
                label="Edit Description"
              />
              <FormControlLabel
                control={
                  <Checkbox 
                    checked={permissions.status} 
                    onChange={(e) => handlePermissionChange('status', e.target.checked)}
                  />
                }
                label="Edit Status"
              />
              {/* Single checkbox for image permissions - sets both image_url and upload_image */}
              <FormControlLabel
                control={
                  <Checkbox 
                    checked={permissions.image_url || permissions.upload_image} 
                    onChange={(e) => handleImagePermissionChange(e.target.checked)}
                  />
                }
                label="Upload Image & Edit URL"
              />
            </FormGroup>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
          <Button onClick={saveRole} variant="contained" disabled={!roleName.trim()}>
            {editingRole ? 'Update' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  )
}
