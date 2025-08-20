import { defineConfig } from 'vite'
// Allow using process.env without adding @types/node
declare const process: any
import react from '@vitejs/plugin-react'

export default defineConfig(() => {
  // Default to localhost for local dev; in docker-compose, set VITE_PROXY_TARGET=http://backend:8000
  const proxyTarget = process.env?.VITE_PROXY_TARGET ?? 'http://localhost:8000'
  return {
    plugins: [react()],
    resolve: {
      dedupe: ['react', 'react-dom']
    },
    optimizeDeps: {
      include: ['react', 'react-dom', 'react/jsx-runtime']
    },
    server: {
      host: '0.0.0.0',
      port: 5173,
      proxy: {
        '/api': {
          target: proxyTarget,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, '')
        },
        // Allow FastAPI Swagger UI (opened at /api/docs) to fetch the OpenAPI JSON
        '/openapi.json': {
          target: proxyTarget,
          changeOrigin: true,
        },
      }
    }
  }
})
