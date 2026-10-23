import { execFileSync } from "node:child_process"
import { resolve } from "node:path"

// All commands run in the repo root, where docker-compose.yml is.
const ROOT = resolve(import.meta.dirname, "../..")
const compose = (...args: string[]) =>
  execFileSync("docker", ["compose", ...args], { cwd: ROOT, stdio: "ignore" })

// Deletes the rate limiter's counters (keys `ratelimit:*`) in the general Redis, so earlier
// requests do not use up a test's budget (anonymous shortening is 10 a minute, sign-up 3).
export function resetRateLimit() {
  compose(
    "exec",
    "-T",
    "redis",
    "sh",
    "-c",
    "redis-cli --scan --pattern 'ratelimit*' | xargs -r redis-cli del"
  )
}

// The Accounts the tests made (emails e2e-*@example.com), with their Short Links first: a link
// points at its Account with ON DELETE RESTRICT.
export function removeTestAccounts() {
  const where = "email LIKE 'e2e-%@example.com'"
  compose(
    "exec",
    "-T",
    "postgres",
    "psql",
    "-U",
    "shortener",
    "-d",
    "url_shortener",
    "-c",
    `DELETE FROM link WHERE account_id IN (SELECT id FROM account WHERE ${where}); DELETE FROM account WHERE ${where};`
  )
}

// Global setup and teardown: start clean, and leave nothing behind (not even a rate limit that
// would block the Creator's own manual testing for a minute).
export default function reset() {
  resetRateLimit()
  removeTestAccounts()
}
