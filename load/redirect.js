// The hot path: Visitors opening Short Links. Open model (a fixed number of requests per second, no
// matter how slowly the server answers), because real Visitors do not wait for each other.
//   load/run.sh redirect            (RATES, HOLD_SECONDS, API_WORKERS can be set)
import http from "k6/http"
import { check } from "k6"
import { SharedArray } from "k6/data"
import exec from "k6/execution"
import { Counter, Trend } from "k6/metrics"
import { BASE, clientHeaders, stepScenarios, summary, thresholdsFor } from "./lib.js"

// Short Links that exist: the codes load/seed.sh put into Postgres (1,000,000 by default). How many
// redirects find their link in the redirect cache is not known before launch, so the test does not
// guess it. TRAFFIC picks one of the two ends, and the sizing (docs/load-testing.md) works out any
// ratio in between from the two measured results:
//   hot   every request names one of the first HOT_LINKS links: after the first touch each is in the
//         cache, so every redirect is a cache hit. This finds the limit of the API itself.
//   cold  every request names a link no earlier request named (each rate uses its own slice of the
//         codes), so every redirect is a cache miss and a Postgres lookup. This finds the limit of
//         Postgres and its connection pool.
// SharedArray keeps one copy of the 1,000,000 codes for all virtual users.
const codes = new SharedArray("codes", () => open("/load/results/codes.txt").trim().split("\n"))
const TRAFFIC = __ENV.TRAFFIC || "hot"
if (TRAFFIC !== "hot" && TRAFFIC !== "cold") throw new Error(`TRAFFIC must be hot or cold, not ${TRAFFIC}`)
const HOT_LINKS = 1000
// Share of requests that name a code that does not exist (typos, scanners). Each one is a Postgres
// lookup the cache cannot answer, so it is the expensive case.
const UNKNOWN_SHARE = Number(__ENV.UNKNOWN_SHARE || 0.02)

const { scenarios, rates } = stepScenarios("redirect", "redirect", "500,1000,2000,4000,8000", 30)
// Cold traffic: the rate that runs k-th gets the codes after those of the rates before it. The total
// (rates x seconds) must stay under the number of codes, or a code is named twice and is cached.
const HOLD = Number(__ENV.HOLD_SECONDS || 30)
const sliceStart = {}
let used = 0
for (const rate of rates) {
  sliceStart[`redirect_${rate}`] = used
  used += rate * HOLD
}
if (TRAFFIC === "cold" && used > codes.length) throw new Error(`cold traffic needs ${used} codes, only ${codes.length} are seeded`)
export const options = {
  scenarios,
  // A redirect is the hop every Visitor waits on, so it must feel instant: 99 of 100 under 100 ms
  // (measured next to the server; the Visitor's network adds its own time).
  thresholds: thresholdsFor("redirect", rates, ["p(95)<50", "p(99)<100"]),
  summaryTrendStats: ["avg", "med", "p(90)", "p(95)", "p(99)", "max"],
}

// Every 302 is one Click the app must count (ADR 0001). load/run.sh CLICK_CHECK=1 compares this total
// with the Click counts the app stored.
const redirected = new Counter("redirects_302")
const knownMs = new Trend("redirect_known_ms", true)
const unknownMs = new Trend("redirect_unknown_ms", true)

const ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
const randomCode = () => Array.from({ length: 7 }, () => ALPHABET[Math.floor(Math.random() * 62)]).join("")

export function redirect() {
  const unknown = Math.random() < UNKNOWN_SHARE
  const code = unknown ? randomCode() : TRAFFIC === "hot" ? codes[Math.floor(Math.random() * HOT_LINKS)] : codes[sliceStart[exec.scenario.name] + exec.scenario.iterationInTest]
  const response = http.get(`${BASE}/api/v1/urls/${code}`, { headers: clientHeaders(), redirects: 0 })
  check(response, { "right answer": (r) => r.status === (unknown ? 404 : 302) })
  if (response.status === 302) redirected.add(1)
  ;(unknown ? unknownMs : knownMs).add(response.timings.duration)
}

export const handleSummary = (data) => summary("redirect", data)
