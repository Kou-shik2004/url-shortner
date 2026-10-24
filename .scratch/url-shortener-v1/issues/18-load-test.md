# 18: Load test and sizing

**What to build:** Before deploying, measure how much load the current code takes on this machine, find the part that breaks first,
and write a sizing argument for the Creator's targets: 100 million daily active users, 1 billion redirects a day, 1 to 5 billion
Short Links (spec, "Load targets"). One laptop cannot reach those numbers. The result is measured limits with tracked metrics, plus
a calculation of how many API cores and general Redis instances the targets need, with every assumption marked.

**Blocks:** 13

**Status:** in progress (plan agreed with the Creator on 2026-10-24; scripts built; first redirect step run done, traffic shape waits for the Creator)

## Decisions (2026-10-24)

The Creator's:
- Goal: measure and size. No performance fix in this ticket; fixes found are listed for a later ticket.
- A rate passes when: redirect p95 < 50 ms and p99 < 100 ms; shorten p95 < 150 ms and p99 < 300 ms; under 0.1% of requests
  fail; no dropped iterations.
- Local only. Vercel does not allow load tests on Hobby or Pro plans, and the Short Links go through Vercel. After deploy, only
  `scripts/smoke.sh` runs against the live site.
- Tests: redirect steps, shorten steps, mixed read and write, soak, failure cases. No worker-scaling test, so the sizing assumes
  the API scales with cores and says so.
- 1 million Short Links in Postgres during the tests.
- Nothing costs money, for tests or for deploy.

Mine, with reasons:
- Tool: k6 (Docker image). It uses little CPU per request, which matters because the load generator and the stack share one
  laptop; it has built-in pass/fail thresholds; the open model (`constant-arrival-rate`) keeps the rate fixed whatever the server
  latency, so slow answers are not hidden (coordinated omission).
- Metrics: the k6 live dashboard and HTML report, plus `load/sample.sh` (CPU and memory per container, Redis ops/s, Postgres
  connections every 5 s). No Prometheus and Grafana: sizing needs the passing rate and the container that saturates first;
  cAdvisor, the usual container exporter, is broken on Docker Desktop for Mac with Docker 29; a `/metrics` endpoint needs
  `prometheus_client` multiprocess mode for several Uvicorn workers, a production change with no job after the test.
- The API container is pinned to `cpus: API_WORKERS`, so "redirects per core" is measured, not inferred.
- This Mac first. Only if a run shows k6 itself is the limit (dropped iterations while the API is below full CPU), the stack
  moves to the Creator's second laptop (32 GB) and k6 stays on the Mac, over a wired network. The Creator is told before that.
- The 1 million links are inserted straight into Postgres with SQL; through the API they would hit the rate limit and take hours.

## Checklist

- [x] `docker-compose.load.yml`: CPU limit on the API
- [x] 1 million links seeded with SQL (12 s); 140 bytes per row measured (97 MB table + 37 MB index, 33-character URL); `load/redirect.js` reads the codes from a file
- [x] `load/mixed.js` (100 reads for every write, as in the spec); `load/run.sh` has `CLICK_CHECK=1`, `FAIL=cache-cold|redis-down`; script test done (2,450 redirects = +2,450 Click counts)
- [ ] Redirect step test, run twice (the 65 dropped iterations at 2,000/s last time are unexplained)
- [ ] Shorten step test
- [ ] Mixed test at 75% of the redirect maximum
- [ ] Soak, 10 minutes at 75%: memory growth, and Click counts exact (Postgres `click_count` + pending Redis counts = 302 answers k6 got)
- [ ] Failure runs: cache Redis emptied mid-test; general Redis stopped and started mid-test (no 5xx)
- [ ] `docs/load-testing.md`: tools, method, results, what broke first, sizing for the targets
- [ ] Spec "Load targets" updated with the measured row size
- [ ] Redis-down proof from 2026-10-24 recorded in ticket 15

## Findings so far (2026-10-24, this Mac; not the final Result)
- Seed: 1,000,000 links in 12 s; 140 bytes a row (97 MB table + 37 MB index, 33-character URL; a longer real URL adds its length).
- Click check works: 2,450 redirects = +2,450 Click counts, before and after a flush (script test).
- Traffic shape: the cache hit ratio of a real service is unknown, so redirects are tested at both ends, `TRAFFIC=hot` (every
  redirect a cache hit: the API's limit) and `TRAFFIC=cold` (every redirect a miss: the Postgres limit). A first run with a skewed
  mix (hit ratio 6% rising to 47%, 33% overall) already failed at 2,000/s: Postgres at 130-150% CPU and its connection pool full
  (SQLAlchemy default: 5 + 10 overflow = 15 per worker, 61 connections seen with 4 workers), the API only at 220%.
- Hot, 4 API CPUs: the API uses all 4 CPUs (about 400%) at 5,000/s; at 8,000/s p95 is 2.1 s. General Redis peaked at 33-38%.
- The "dropped iterations" of last session were k6's own: too few virtual users were prepared (50). With 100 to 3,000 prepared, a
  2,000/s run has 0 drops (p95 2.5 ms, p99 29 ms), with the sampler on or off (so the sampler does not disturb the numbers).
- Noise: on this Mac the Docker VM has 8 CPUs on 4 fast + 4 efficiency cores, and Brave, WindowServer and the VM share them. The
  same rate gives p99 from 29 ms (one run) to 150-450 ms (the full step run). Low-rate pass/fail is therefore not reliable here.

## Result
_Not run yet._
