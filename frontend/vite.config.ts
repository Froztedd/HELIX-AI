import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5050,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        ws: true, // proxy WebSocket connections
      },
    },
  },
  build: {
    outDir: "../helix/static",
    emptyOutDir: true,
  },
});
