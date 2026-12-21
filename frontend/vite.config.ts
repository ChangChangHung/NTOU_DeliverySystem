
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
        login: fileURLToPath(new URL('./login.html', import.meta.url)),
      },
    },
  },
  server: {
    proxy: {
      '/api': {
        // 預設連何松諺架的後端；要連自己電腦的後端時，設定 NTOU_API_TARGET=http://127.0.0.1:5000
        target: process.env.NTOU_API_TARGET || 'https://api.deliverysystembackendntouse11511.dpdns.org',
        changeOrigin: true,
      },
    },
  },
})
