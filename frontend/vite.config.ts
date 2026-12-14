import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      "/api/v1/health": { target: "http://api:8000", changeOrigin: true },
      "/api/v1/auth": { target: "http://api:8000", changeOrigin: true },
      "/api/v1/admin/access": { target: "http://api:8000", changeOrigin: true },
      "/api/v1/admin/users": { target: "http://api:8000", changeOrigin: true },
    },
  },
});
