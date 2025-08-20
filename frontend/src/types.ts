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
