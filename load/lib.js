// Shared parts of the k6 load tests (see docs/load-testing.md).
import http from "k6/http"
import { textSummary } from "https://jslib.k6.io/k6-summary/0.1.0/index.js"

// The API of the load stack (docker-compose.load.yml), reached over the Compose network.
export const BASE = __ENV.BASE_URL || "http://api:8000"
// The same secret as docker-compose.load.yml. With it the backend believes X-Forwarded-For, so every
// request can come from a different client IP, as it would from real Visitors (ADR 0004).
const PROXY_SECRET = "load-test-secret"

const octet = (from, to) => from + Math.floor(Math.random() * (to - from + 1))
// A different public-looking IPv4 address per request. One address for all requests would be
// refused by the per-IP rate limit long before the servers feel any load.
export const randomIp = () => `${octet(1, 223)}.${octet(0, 255)}.${octet(0, 255)}.${octet(1, 254)}`
export const clientHeaders = () => ({
  "X-Origin-Secret": PROXY_SECRET,
  "X-Forwarded-For": randomIp(),
})

// 302 (a link) and 404 (an unknown code) are both right answers of the redirect route, so neither
// counts as a failed request.
http.setResponseCallback(http.expectedStatuses(200, 201, 302, 404))

// One scenario per request rate, run one after the other, so each rate has its own latency and
// error numbers (the `scenario` tag) and the first rate that breaks the thresholds shows where
// the system stops coping. RATES is requests per second, comma separated.
export function stepScenarios(prefix, exec, defaultRates, defaultHold) {
  const rates = (__ENV.RATES || defaultRates).split(",").map(Number)
  const hold = Number(__ENV.HOLD_SECONDS || defaultHold)
  // Pause between rates, so one rate's backlog does not count against the next.
  const gap = 10
  const scenarios = {}
  rates.forEach((rate, i) => {
    scenarios[`${prefix}_${rate}`] = {
      executor: "constant-arrival-rate",
      exec,
      rate,
      timeUnit: "1s",
      duration: `${hold}s`,
      startTime: `${i * (hold + gap)}s`,
      // Virtual users are only the connections that carry the requests; the rate is what is fixed.
      // Enough are ready for a quarter of a second of stall: when none is free k6 drops the request
      // instead of sending it late, and a dropped request hides exactly the slow answer the test is
      // looking for. (Starting more virtual users during the run is slow, so they are made up front.)
      preAllocatedVUs: Math.min(Math.max(100, Math.ceil(rate / 4)), 3000),
      maxVUs: 4000,
    }
  })
  return { scenarios, rates }
}

export function thresholdsFor(prefix, rates, latency) {
  const thresholds = { dropped_iterations: [] }
  for (const rate of rates) {
    const tag = `{scenario:${prefix}_${rate}}`
    thresholds[`http_req_duration${tag}`] = latency
    // Less than 0.1% of requests may fail (a 5xx, a timeout or a refused connection).
    thresholds[`http_req_failed${tag}`] = ["rate<0.001"]
    // An iteration k6 could not start because every virtual user was busy: the system answered too
    // slowly to keep the promised rate. Any is a failure of that rate.
    thresholds[`dropped_iterations${tag}`] = ["count==0"]
  }
  return thresholds
}

export function summary(name, data) {
  return {
    stdout: textSummary(data, { indent: " ", enableColors: false }),
    [`/load/results/${name}-summary.json`]: JSON.stringify(data),
  }
}
