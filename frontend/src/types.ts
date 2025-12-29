export type Product = {
  _id: string
  sku: string
  barcode: string
  name: string
  price: number
  location?: string
  description?: string
  status: 'active' | 'inactive' | 'disabled'
  image_url?: string
}

export type FieldPermissions = {
  name: boolean
  price: boolean
  location: boolean
  description: boolean
  status: boolean
  image_url: boolean
  upload_image: boolean
  sku_barcode: boolean
}

export type Role = {
  id: string
  role_name: string
  description?: string
  permissions: FieldPermissions
  built_in?: boolean
  created_at?: string
  updated_at?: string
}

export type User = {
  id: string
  email: string
  full_name?: string
  role: string
  custom_role?: boolean
  is_active: boolean
}
