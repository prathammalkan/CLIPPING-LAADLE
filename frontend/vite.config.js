import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const proxyConfig = {
  '/api': {
    target: 'http://127.0.0.1:8000',
    changeOrigin: true,
  },
  '/media': {
    target: 'http://127.0.0.1:8000',
    changeOrigin: true,
  },
  '/motion': {
    target: 'http://127.0.0.1:3000',
    changeOrigin: true,
    rewrite: (p) => p.replace(/^\/motion/, ''),
  },
}

export default defineConfig({
  envDir: '..',
  plugins: [react()],
  build: {
    target: 'es2022',
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom'],
        },
      },
    },
    chunkSizeWarningLimit: 700,
  },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    allowedHosts: true,
    proxy: proxyConfig,
  },
  preview: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    allowedHosts: true,
    proxy: proxyConfig,
  },
  optimizeDeps: {
    include: ['react', 'react-dom'],
  },
})
