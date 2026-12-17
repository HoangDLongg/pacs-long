import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { viteCommonjs } from '@originjs/vite-plugin-commonjs'   // ← Dùng cái này thay vì vite-plugin-commonjs
import path from 'path'

export default defineConfig({
  plugins: [
    react(),
    viteCommonjs(),        // Quan trọng: plugin này xử lý tốt hơn với các module codec
  ],

  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },

  server: {
    port: 5173,
    allowedHosts: true,   // cho phép truy cập qua tunnel (Cloudflare / ngrok)
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        timeout: 600000,
        proxyTimeout: 600000,
      },
      // Chatbot RAG service (port 8001) — cùng origin để dùng được qua tunnel
      '/rag': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/rag/, ''),
        timeout: 600000,
        proxyTimeout: 600000,
      },
    },
    headers: {
      'Cross-Origin-Opener-Policy': 'same-origin',
      'Cross-Origin-Embedder-Policy': 'credentialless',   // credentialless cho phép proxy API hoạt động
    },
  },

  optimizeDeps: {
    exclude: [
      '@cornerstonejs/dicom-image-loader',
      '@cornerstonejs/codec-libjpeg-turbo-8bit',
      '@cornerstonejs/codec-libjpeg-turbo-12bit',   // thêm nếu có
      '@cornerstonejs/codec-charls',
      '@cornerstonejs/codec-openjpeg',
      '@cornerstonejs/codec-openjph',
    ],
    include: ['dicom-parser'],
  },

  worker: {
    format: 'es',
  },

  // `vite preview` (bản build production) dùng lại proxy/headers/allowedHosts của server
  preview: {
    port: 4173,
  },

  assetsInclude: ['**/*.wasm'],

  build: {
    commonjsOptions: {
      include: [/node_modules/],
    },
  },
})