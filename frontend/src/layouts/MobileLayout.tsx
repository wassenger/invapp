import { PropsWithChildren } from 'react'
import { Box, BottomNavigation, BottomNavigationAction, AppBar, Toolbar, Typography } from '@mui/material'
import CameraAltIcon from '@mui/icons-material/CameraAlt'
import Inventory2Icon from '@mui/icons-material/Inventory2'
import AdminPanelSettingsIcon from '@mui/icons-material/AdminPanelSettings'
import { useNavigate } from 'react-router-dom'

export default function MobileLayout({ children }: PropsWithChildren) {
  const navigate = useNavigate()
  return (
    <Box sx={{ pb: 7 }}>
      <AppBar position="fixed"><Toolbar><Typography variant="h6">nrnFind</Typography></Toolbar></AppBar>
      <Toolbar />
      <Box sx={{ p: 2 }}>{children}</Box>
      <Box sx={{ position: 'fixed', bottom: 0, left: 0, right: 0 }}>
        <BottomNavigation showLabels>
          <BottomNavigationAction label="List" icon={<Inventory2Icon />} onClick={() => navigate('/')} />
          <BottomNavigationAction label="Scan" icon={<CameraAltIcon />} onClick={() => navigate('/scan')} />
          <BottomNavigationAction label="Admin" icon={<AdminPanelSettingsIcon />} onClick={() => navigate('/admin')} />
        </BottomNavigation>
      </Box>
    </Box>
  )
}
