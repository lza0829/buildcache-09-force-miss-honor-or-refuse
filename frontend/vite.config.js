import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// 本地端到端验证时把 /api 透传到 FastAPI；容器生产链路走 nginx，不受此配置影响。
const apiTarget = process.env.VITE_API_TARGET || "http://127.0.0.1:13400";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    proxy: { "/api": { target: apiTarget, changeOrigin: true } },
  },
  preview: {
    host: true,
    port: 4173,
    proxy: { "/api": { target: apiTarget, changeOrigin: true } },
  },
});
