import type { CreateClientConfig } from "./client/client.gen"

// Empty base URL: every request is relative (`/api/v1/...`). In development the Vite proxy
// forwards it to the API; in production the Vercel rewrites do (ADR 0004).
export const createClientConfig: CreateClientConfig = (config) => ({
  ...config,
  baseUrl: "",
})
