import { defineConfig } from "@playwright/test"

// End-to-end tests run in a real browser against the real stack: `docker compose up` (API,
// Postgres, Redis) plus the Vite dev server, which this config starts when it is not running.
export default defineConfig({
  testDir: "./e2e",
  // One worker, in file order: every test shares the 10 requests per minute that an anonymous
  // client may make, so the requests are budgeted and the 429 test runs last.
  workers: 1,
  fullyParallel: false,
  globalSetup: "./e2e/reset-rate-limit.ts",
  globalTeardown: "./e2e/reset-rate-limit.ts",
  use: {
    baseURL: "http://localhost:5173",
    // The Expiry is shown in the browser's time zone; fixing it makes the expected text exact.
    timezoneId: "UTC",
    permissions: ["clipboard-read", "clipboard-write"],
  },
  webServer: {
    command: "npm run dev -- --port 5173 --strictPort",
    url: "http://localhost:5173",
    reuseExistingServer: true,
  },
})
