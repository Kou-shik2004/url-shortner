// Reads and writes at the same time: Visitors opening Short Links while Creators make new ones, 100
// reads for every write (the ratio assumed in the spec, "Load targets"). It shows whether writes slow
// the redirects down. Both run at a fixed rate for HOLD_SECONDS (open model, as in the other tests).
//   READ_RATE=3000 load/run.sh mixed        (writes per second = READ_RATE / 100)
import { redirect } from "./redirect.js"
import { shorten } from "./shorten.js"
import { summary } from "./lib.js"

export { redirect, shorten }

const READ_RATE = Number(__ENV.READ_RATE || 3000)
const WRITE_RATE = Math.max(1, Math.round(READ_RATE / 100))
const HOLD = `${Number(__ENV.HOLD_SECONDS || 120)}s`

export const options = {
  scenarios: {
    mixed_reads: {
      executor: "constant-arrival-rate",
      exec: "redirect",
      rate: READ_RATE,
      timeUnit: "1s",
      duration: HOLD,
      preAllocatedVUs: Math.min(Math.max(50, Math.ceil(READ_RATE / 20)), 1000),
      maxVUs: 4000,
    },
    mixed_writes: {
      executor: "constant-arrival-rate",
      exec: "shorten",
      rate: WRITE_RATE,
      timeUnit: "1s",
      duration: HOLD,
      preAllocatedVUs: 50,
      maxVUs: 500,
    },
  },
  // The same limits as the separate tests (load/redirect.js, load/shorten.js), each for its own scenario.
  thresholds: {
    "http_req_duration{scenario:mixed_reads}": ["p(95)<50", "p(99)<100"],
    "http_req_duration{scenario:mixed_writes}": ["p(95)<150", "p(99)<300"],
    "http_req_failed{scenario:mixed_reads}": ["rate<0.001"],
    "http_req_failed{scenario:mixed_writes}": ["rate<0.001"],
    "dropped_iterations{scenario:mixed_reads}": ["count==0"],
    "dropped_iterations{scenario:mixed_writes}": ["count==0"],
  },
  summaryTrendStats: ["avg", "med", "p(90)", "p(95)", "p(99)", "max"],
}

export const handleSummary = (data) => summary("mixed", data)
