import type { CreateClientConfig } from "./client/client.gen"
import { getAccessToken } from "./auth/token"

// Empty base URL: every request is relative (`/api/v1/...`). In development the Vite proxy
// forwards it to the API; in production the Vercel rewrites do (ADR 0004).
export const createClientConfig: CreateClientConfig = (config) => ({
  ...config,
  baseUrl: "",
  // Sent as a Bearer token on the routes that take one; a signed-out Creator sends none.
  auth: () => getAccessToken(),
})
