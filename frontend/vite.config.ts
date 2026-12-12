
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  build: {
    rolldownOptions: {
      input: {
        main: fileURLToPath(new URL('./index.html', import.meta.url)),
        driver: fileURLToPath(new URL('./driver.html', import.meta.url)),
        delivererOrders: fileURLToPath(new URL('./deliverer-orders.html', import.meta.url)),
        buyerOrders: fileURLToPath(new URL('./buyer-orders.html', import.meta.url)),
        reviews: fileURLToPath(new URL('./reviews.html', import.meta.url)),
        admin: fileURLToPath(new URL('./admin.html', import.meta.url)),
      },
    },
  },
  server: {
    proxy: {
      '/api': {
        target: process.env.NTOU_API_TARGET || 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
    },
  },
})
