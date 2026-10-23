import { execFileSync } from "node:child_process"
import { resolve } from "node:path"

// Deletes the rate limiter's counters (keys `ratelimit:*`) in the general Redis of the Compose
// stack. Run before the suite so earlier requests do not use up its budget, and after it so the
// 429 test does not leave the Creator locked out of manual testing for a minute.
export default function resetRateLimit() {
  execFileSync(
    "docker",
    [
      "compose",
      "exec",
      "-T",
      "redis",
      "sh",
      "-c",
      "redis-cli --scan --pattern 'ratelimit*' | xargs -r redis-cli del",
    ],
    { cwd: resolve(import.meta.dirname, "../.."), stdio: "ignore" }
  )
}
