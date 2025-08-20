import { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'

export default function RequireAdmin({ children }: { children: ReactNode }) {
  const location = useLocation()
  const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null
  const role = typeof window !== 'undefined' ? localStorage.getItem('role') : null
  if (!token) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }
  if (role !== 'admin') {
    return <Navigate to="/" replace />
  }
  return <>{children}</>
}
