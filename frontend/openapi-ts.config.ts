import { defineConfig } from "@hey-api/openapi-ts"

// Regenerate with `npm run generate-client` whenever the backend API changes. The backend must be
// running (`docker compose up`); Swagger is served only when ENVIRONMENT=local.
export default defineConfig({
  input: "http://localhost:8000/openapi.json",
  output: "src/client",
  plugins: [
    { name: "@hey-api/client-fetch", runtimeConfigPath: "./src/hey-api.ts" },
    "@tanstack/react-query",
  ],
})
