import { defineConfig } from "vitest/config";
import { loadEnv } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Limit what the built page may load or contact. Development mode is left out
 * because Vite's live reload needs inline scripts.
 */
function contentSecurityPolicy(apiUrls) {
  const policy = [
    "default-src 'self'",
    `connect-src 'self' ${apiUrls.map((url) => new URL(url).origin).join(" ")}`,
    "img-src 'self' data:",
    "style-src 'self' 'unsafe-inline'", // Charts set inline styles.
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'self'",
  ].join("; ");
  return {
    name: "content-security-policy",
    apply: "build",
    transformIndexHtml: () => [
      {
        tag: "meta",
        attrs: { "http-equiv": "Content-Security-Policy", content: policy },
        injectTo: "head-prepend",
      },
    ],
  };
}

export default defineConfig(({ mode }) => {
  const { VITE_API_URL } = loadEnv(mode, process.cwd(), "VITE_");
  return {
    plugins: [
      react(),
      // Without a setting the page uses the API on its own host name (src/api.js).
      contentSecurityPolicy(
        VITE_API_URL
          ? [VITE_API_URL]
          : ["http://localhost:8000", "http://127.0.0.1:8000"]
      ),
    ],
    // Ports are fixed because the backend's CORS list (backend/app/config.py)
    // allows only these origins.
    server: { port: 5173, strictPort: true },
    preview: { port: 4173, strictPort: true },
    test: {
      environment: "jsdom",
      globals: true,
      setupFiles: "./src/test/setup.js",
    },
  };
});
