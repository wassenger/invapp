import { useNavigate } from 'react-router-dom'
import Scanner from '../components/Scanner'

export default function Scan() {
  const navigate = useNavigate()
  return <Scanner onResult={(code) => navigate(`/product/search/${encodeURIComponent(code)}`)} />
}
