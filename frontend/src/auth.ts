export function isAuthed() {
  return !!localStorage.getItem('token')
}

export function logout() {
  localStorage.removeItem('token')
}
