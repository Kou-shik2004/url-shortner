import { resolve } from "node:path"
import tailwindcss from "@tailwindcss/vite"
import { tanstackRouter } from "@tanstack/router-plugin/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vitest/config"

// Inside Docker Compose the API is at http://api:8000, not localhost, so the frontend service sets this.
const API = process.env.API_PROXY_TARGET ?? "http://localhost:8000"

// https://vite.dev/config/
export default defineConfig({
  // The router plugin must come before react() (it generates src/routeTree.gen.ts).
  plugins: [
    tanstackRouter({ target: "react", autoCodeSplitting: true }),
    react(),
    tailwindcss(),
  ],
  resolve: {
    alias: {
      "@": resolve(import.meta.dirname, "./src"),
    },
  },
  // The dev proxy mirrors the Vercel rewrites (ADR 0004), so the page uses relative URLs only.
  server: {
    proxy: {
      "/api": API,
      // A Short Code is exactly 7 characters of [0-9a-zA-Z] (backend constants/links.py). The anchors
      // keep Vite's own paths (/src/..., /@vite/..., anything with a dot) out of the proxy.
      "^/[0-9a-zA-Z]{7}$": {
        target: API,
        rewrite: (path) => `/api/v1/urls${path}`,
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test-setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
  },
})
