import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// base './' 以便打包后通过 file:// 加载
export default defineConfig({
  base: './',
  plugins: [vue()],
  server: { port: 5173, strictPort: true },
})
