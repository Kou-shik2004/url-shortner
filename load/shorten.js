// The write path: new Short Links. Each one is a Postgres insert with a unique Short Code.
//   load/run.sh shorten
import http from "k6/http"
import { check } from "k6"
import { BASE, clientHeaders, stepScenarios, summary, thresholdsFor } from "./lib.js"

const { scenarios, rates } = stepScenarios("shorten", "shorten", "50,100,200,400", 30)
export const options = {
  scenarios,
  // A Creator waits on this with a spinner, and it commits to the database, so it gets more time
  // than a redirect: 99 of 100 under 300 ms.
  thresholds: thresholdsFor("shorten", rates, ["p(95)<150", "p(99)<300"]),
  summaryTrendStats: ["avg", "med", "p(90)", "p(95)", "p(99)", "max"],
}

export function shorten() {
  const body = JSON.stringify({ url: `https://example.com/load/${Date.now()}-${Math.random()}` })
  const response = http.post(`${BASE}/api/v1/urls`, body, {
    headers: { ...clientHeaders(), "Content-Type": "application/json" },
  })
  check(response, { created: (r) => r.status === 201 })
}

export const handleSummary = (data) => summary("shorten", data)
