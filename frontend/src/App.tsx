import React, { useState } from 'react'
import { Routes, Route, Link, useNavigate, useLocation } from 'react-router-dom'
import { AppBar, Toolbar, Typography, Container, BottomNavigation, BottomNavigationAction, Box, Button } from '@mui/material'
import CameraAltIcon from '@mui/icons-material/CameraAlt'
import Inventory2Icon from '@mui/icons-material/Inventory2'
import AdminPanelSettingsIcon from '@mui/icons-material/AdminPanelSettings'
import Home from './pages/Home'
import ProductDetail from './pages/ProductDetail'
import Admin from './pages/Admin'
import Scan from './pages/Scan'
import Login from './pages/Login'
import Users from './pages/Users'
import Roles from './pages/Roles'
import AuditLog from './pages/AuditLog'
import RequireAuth from './components/RequireAuth'
import RequireAdmin from './components/RequireAdmin'

export default function App() {
  const navigate = useNavigate()
  const location = useLocation()
  const [nav, setNav] = useState(0)
  // Update selected tab based on route
  function tabIndex(pathname: string) {
    if (pathname.startsWith('/scan')) return 1
    if (pathname.startsWith('/admin')) return 2
    return 0
  }
  
  // keep nav state in sync with route
  React.useEffect(() => {
    setNav(tabIndex(location.pathname))
  }, [location.pathname])
  function logout() {
  localStorage.removeItem('token')
  localStorage.removeItem('role')
    navigate('/')
  }

  return (
    <Box sx={{ pb: 7 }}>
      <AppBar position="fixed">
        <Toolbar sx={{ position: 'relative' }}>
          {/* Centered title */}
          <Typography variant="h6" sx={{ position: 'absolute', left: '50%', transform: 'translateX(-50%)' }}>nrnFind</Typography>
          {/* Right side actions */}
          <Box sx={{ ml: 'auto', display: 'flex', alignItems: 'center', gap: 1 }}>
            {!!localStorage.getItem('token') ? (
              <Button color="inherit" onClick={logout}>Logout</Button>
            ) : (
              <Button color="inherit" onClick={() => { navigate('/login'); }}>Login</Button>
            )}
          </Box>
        </Toolbar>
      </AppBar>

      <Toolbar />
      <Container maxWidth="sm" sx={{ mt: 2 }}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<RequireAuth><Home /></RequireAuth>} />
          <Route path="/product/:id" element={<RequireAuth><ProductDetail /></RequireAuth>} />
          <Route path="/product/search/:q" element={<RequireAuth><ProductDetail /></RequireAuth>} />
          <Route path="/scan" element={<RequireAuth><Scan /></RequireAuth>} />
          <Route path="/admin/*" element={<RequireAdmin><Admin /></RequireAdmin>} />
          <Route path="/admin/users" element={<RequireAdmin><Users /></RequireAdmin>} />
          <Route path="/admin/roles" element={<RequireAdmin><Roles /></RequireAdmin>} />
          <Route path="/admin/audit" element={<RequireAdmin><AuditLog /></RequireAdmin>} />
        </Routes>
      </Container>

      <Box sx={{ position: 'fixed', bottom: 0, left: 0, right: 0 }}>
        <BottomNavigation
          showLabels
          value={nav}
          onChange={(_, v) => setNav(v)}
        >
          <BottomNavigationAction label="List" icon={<Inventory2Icon />} onClick={() => navigate('/')} />
          <BottomNavigationAction label="Scan" icon={<CameraAltIcon />} onClick={() => navigate('/scan')} />
          {localStorage.getItem('role') === 'admin' && (
            <BottomNavigationAction label="Admin" icon={<AdminPanelSettingsIcon />} onClick={() => navigate('/admin')} />
          )}
        </BottomNavigation>
      </Box>
    </Box>
  )
}
