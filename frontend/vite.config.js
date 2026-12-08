import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const apiTarget = process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      // 开发时把 /api 请求代理到 Django 后端
      '/api': {
        target: apiTarget,
        changeOrigin: true,
      },
      // 媒体文件也代理
      '/media': {
        target: apiTarget,
        changeOrigin: true,
      },
      // 动态 sitemap / RSS 代理到 Django
      '/sitemap.xml': {
        target: apiTarget,
        changeOrigin: true,
      },
      '/rss.xml': {
        target: apiTarget,
        changeOrigin: true,
      },
    },
  },
})
