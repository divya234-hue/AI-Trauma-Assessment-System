import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Ports are fixed because the backend's CORS list (backend/app/config.py)
// allows only these origins.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
  preview: { port: 4173, strictPort: true },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.js",
  },
});
