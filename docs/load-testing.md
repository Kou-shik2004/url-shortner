# Load testing (ticket 18)

**Read this whole file first when the Creator says "Continue the load testing".** It is the single context for that job: why,
what exists, what is decided, the machine setup, the exact runs in order, how to write the results, and the mistakes already
made. Ticket: `.scratch/url-shortener-v1/issues/18-load-test.md`. Targets: spec, "Load targets".

Status (2026-10-24): tooling built and checked on the Creator's MacBook (M2). The Mac is too noisy for final numbers (see
"Why the Lenovo"). **Next: run everything below on the Creator's Lenovo (Ubuntu 22.04), archive the results, commit and push.**

## Rules for this session (from the Creator; they apply on top of `CLAUDE.md` and `.claude/rules/`)
- Simple English. Answer what was asked.
- **Before any command that runs longer than a minute, say in plain words what it is and why, then run it.** The Creator was
  angry about long runs started without telling them.
- Do not ask the Creator many questions. Decide small things yourself and give the reason once. Ask (with `AskUserQuestion`,
  no recommended option) only for a real design choice, and only once per topic.
- **Nothing costs money**: no paid plans, no cloud load generators. Load tests run on the Lenovo only, never against Vercel or
  Render (Vercel forbids load tests on Hobby and Pro plans).
- Do a short run of a script before a long run, and read the numbers for signs that the setup (not the system) is the limit.
- Research before building a new thing (RPI: research, plan, implement). The connected Firecrawl and Apify tools can fetch pages;
  if a tool is missing, tell the Creator exactly what to install.
- Git: results and doc edits from this job are **approved to be committed and pushed** by the Creator (2026-10-24: "after we do
  load testing, we will upload the results to the Git repository, then we will push it"). Follow `.claude/rules/git.md`: a
  Conventional Commit, no AI attribution line, never force-push. Commit only the load-test files (list below), nothing else.

## Goal
Measure how much load the current code takes on one machine, find the part that breaks first, and write a sizing argument for
the Creator's targets: 100 million daily active users, 1 billion redirects a day, 1 to 5 billion Short Links. One laptop cannot
reach these; the answer is measured limits with tracked metrics, plus a calculation of how many API cores and general Redis
instances the targets need, every assumption marked. **No performance fixes in this ticket**: bottlenecks found are listed for a
later ticket (the Creator decided).

A rate **passes** when: redirect p95 < 50 ms and p99 < 100 ms; shorten p95 < 150 ms and p99 < 300 ms; under 0.1% of requests
fail; no dropped iterations. (The Creator confirmed these.)

## Tool and method (decided; reasons)
- **k6**, run from its Docker image (`grafana/k6`); nothing is installed on the machine. Low CPU per request (matters because
  the load generator and the stack share one machine), built-in pass/fail thresholds, and an **open model**
  (`constant-arrival-rate`): the rate is fixed whatever the server latency, so slow answers are not hidden (coordinated
  omission). Locust is Python and closed-model by default; JMeter is heavier.
- **Metrics**: the k6 live dashboard (`http://localhost:5665` while a run goes), the HTML report, and `load/sample.sh` (CPU and
  memory per container, Redis ops/s, cache hits and misses, Postgres connections, every 5 s, to a CSV). **No Prometheus or
  Grafana**: sizing needs the passing rate and the container that saturates first; the usual container exporter (cAdvisor) is
  broken on Docker Desktop for Mac; a `/metrics` endpoint needs multiprocess mode for several Uvicorn workers (a production
  change with no job after the test); extra containers take CPU from the machine being measured.
- **Stack**: `docker-compose.load.yml` on top of `docker-compose.yml`, project name `shorty-load` (own volumes, so dev data is
  never touched): no reload, no bind mount, `API_WORKERS` Uvicorn processes (default 4) and the API container pinned to that many
  CPUs (`cpus:`), `ENVIRONMENT=production`, `RATELIMIT_PROXY_SECRET=load-test-secret` (k6 sends a random `X-Forwarded-For` per
  request so the per-IP rate limit sees many clients), API on host port 8001.
- **Data**: 1,000,000 Short Links inserted straight into Postgres by `load/seed.sql` (through the API it would hit the rate limit
  and take hours), 12 s. Measured **140 bytes a row** (97 MB table + 37 MB index) with a 33-character URL; a real URL adds its
  own length. Codes go to `load/results/codes.txt`.
- **Traffic**: the cache hit ratio of a real service is unknown and any skew is a guess, so redirects are tested at **both ends**:
  `TRAFFIC=hot` (every request names one of 1,000 links, so every redirect is a cache hit: the limit of the API itself) and
  `TRAFFIC=cold` (every request names a link no earlier request named, so every redirect is a cache miss and a Postgres
  lookup: the limit of Postgres and its pool). 2% of requests name a code that does not exist (typos, scanners). The capacity at
  any ratio in between comes from the two measured ends (see Sizing).
- Every run starts with a freshly recreated API container and an empty cache Redis, so runs compare.

## Files
| File | Job |
|---|---|
| `docker-compose.load.yml` | production-like stack override (see above) |
| `load/run.sh redirect\|shorten\|mixed` | starts the stack, seeds, runs k6 and the sampler; settings are env vars (top of the file) |
| `load/redirect.js`, `shorten.js`, `mixed.js`, `lib.js` | the k6 scripts; `lib.js` holds the shared step scenarios and thresholds |
| `load/seed.sh`, `seed.sql` | 1,000,000 links in Postgres, and `load/results/codes.txt` |
| `load/clicks.sh` | total Click count (Postgres + pending in Redis), for the click check |
| `load/sample.sh` | the server sampler |
| `load/summarize.py <run>` | table of one run: per rate p95, p99, max, failed, dropped, verdict |
| `load/archive.sh <label>` | copies numbers to `docs/load-results/<label>/` for committing |
| `scripts/setup-ubuntu.sh` | one-time machine setup (below) |
| `docs/claude-setup/` | the Creator's Claude settings, rules, memory (installed by the setup script) |

## Machine setup (Lenovo, Ubuntu 22.04) — once
1. Claude Code is already installed. Clone: `git clone git@github.com:Kou-shik2004/url-shortner.git && cd url-shortner`.
2. `bash scripts/setup-ubuntu.sh` (asks for sudo once). It installs git, curl, python3, bc, **Docker Engine + Compose plugin from
   Docker's apt repository** (Compose 2.24+ is needed for the `!reset` / `!override` tags; Ubuntu's `docker.io` is too old),
   adds the user to the `docker` group, pulls the k6 image, sets the performance power profile, copies `.env.example` to `.env`
   (docker compose needs it; `.env` is not in git), and installs the Claude setup.
3. Log out and in (or `newgrp docker`). Check: `docker compose version` (2.24 or newer) and `docker run --rm hello-world`.
4. Start Claude Code in the repo and say "Continue the load testing". Write the printed CPU model, thread count and RAM into the
   Results section below.
5. **Before every long run**: plugged in, performance mode, browser and other apps closed, no other containers running
   (`docker ps`; the dev stack `url-shortner-*` must be stopped: `docker compose down`, keep volumes).

## Why the Lenovo (not the Mac)
On the Mac the Docker VM has 8 CPUs mapped onto the M2's 4 fast + 4 efficiency cores; Brave, WindowServer and the VM compete
with the test. The same rate gave a p99 of 29 ms in one run and 150-450 ms in a full step run, so low-rate pass/fail could not be
trusted. Docker on Linux has no VM and the CPU pin (`cpus:`) works through cgroups. Everything (stack, k6, sampler) runs on the
Lenovo; the Mac is not used.

## Runs, in order (announce each before it starts; time in brackets)
`API_WORKERS` stays **4** for every run, so results compare with the Mac (the Creator removed the worker-scaling test; the
sizing therefore assumes the API scales with cores and says so). Read each run with
`python3 load/summarize.py load/results/<run>` (the run name is printed at the end; the files are in `load/results/`).

0. **Script check** (about 2 min): `CLICK_CHECK=1 TRAFFIC=hot RATES=500 HOLD_SECONDS=5 load/run.sh redirect`. It must print
   `click check PASS`. Not a result; delete its files afterwards.
1. **Redirect, hot** (about 6 min): `TRAFFIC=hot RATES=1000,2000,3000,4000,5000,6000,8000 HOLD_SECONDS=30 load/run.sh redirect`.
   If the Lenovo is faster than the Mac, keep stepping up (10000, 12000, ...) until two rates in a row fail. The highest passing
   rate is the **hot maximum**. Run it twice; if the two disagree about pass/fail at a rate, say so.
2. **Redirect, cold** (about 5 min): `TRAFFIC=cold RATES=250,500,1000,1500,2000,3000 HOLD_SECONDS=30 load/run.sh redirect`
   (the total of rate x seconds must stay under 1,000,000 codes; the script stops if it does not). The highest passing rate is the
   **cold maximum**. Watch Postgres CPU and the connection count (the SQLAlchemy pool is the default 5 + 10 overflow = 15 per
   worker, 60 for 4 workers).
3. **Shorten** (about 4 min): `load/run.sh shorten` (default 50, 100, 200, 400 writes/s; raise if all pass).
4. **Mixed** (about 3 min): `READ_RATE=<75% of the hot maximum> HOLD_SECONDS=120 TRAFFIC=hot load/run.sh mixed` (writes are a
   hundredth of the reads, the ratio assumed in the spec).
5. **Soak** (about 13 min): `CLICK_CHECK=1 TRAFFIC=hot RATES=<75% of the hot maximum> HOLD_SECONDS=600 load/run.sh redirect`.
   Check API memory in the CSV (does it keep growing?) and that `click check PASS` is printed (Click counts exact).
6. **Failure runs** (about 4 min each), at 50% of the hot maximum, `TRAFFIC=hot HOLD_SECONDS=180`:
   - `FAIL=cache-cold RATES=<50%> ... load/run.sh redirect` (cache Redis emptied after 60 s). Expect: latency may rise briefly; 0 failed requests.
   - `FAIL=redis-down RATES=<50%> ... load/run.sh redirect` (general Redis stopped after 60 s for 60 s). Expect: redirects keep
     answering 302/404, **0 failed requests (no 5xx)** (ticket 15 behaviour); latency is reported, not judged. Clicks counted
     during the outage are lost by design (ADR 0001), so no click check here.
   The injected steps are in `<run>-events.csv`; line them up with `<run>-server.csv`.
7. When a number looks odd (a rate fails below an easy rate, p99 jumps), re-run that rate alone before writing it down.

## Findings from the Mac (for comparison; 4 API CPUs on the M2 VM, noisy)
- A first run with a skewed mix (hit ratio rose from 6% to 47%, 33% overall) failed the pass rule already at 2,000/s: Postgres at
  130-150% CPU and its pool full (61 connections), the API only at 220%.
- Hot: the API used all 4 CPUs (about 400%) at 5,000/s; at 8,000/s p95 was 2.1 s. General Redis peaked at 33-38% CPU, cache Redis
  at about 18%, Postgres about 17%. API memory grew from about 330 to 480-550 MB over a run (not yet judged: the soak decides).
- The "dropped iterations" in the first runs were k6's own (see Mistakes). A 2,000/s hot run with enough virtual users had 0 drops,
  p95 2.5 ms, p99 29 ms, with the sampler on or off.
- The click check works: 2,450 redirects gave exactly +2,450 Click counts, before and after a flush.
- Per redirect the app makes 2 round trips to the general Redis (one rate-limit Lua script, one `INCRBY clicks:<code>`) and 1 to
  the cache Redis. The Redis-down behaviour (sign-up, login, logout, anonymous shorten and redirect keep working; refresh answers
  503) was proved with a really stopped container on 2026-10-24; record it in ticket 15's Result.

## Mistakes already made (do not repeat)
- **Too few pre-allocated k6 virtual users** (50) made k6 drop requests when the server stalled for a moment; the drops looked
  like server failures and hid the slow answers. `lib.js` now prepares `rate / 4` (100 to 3,000). If drops show up again, look at
  this first.
- The old k6 `setup()` seeded 2,000 links through the API with the URL prefix `https://example.com/seed/`; the new seed uses
  `https://example.com/load-seed/`. Never reuse a prefix, or `load/seed.sh` thinks the links already exist.
- Pending Click counts of deleted links make the click check look like lost Clicks (the next flush throws them away);
  `CLICK_CHECK=1` therefore empties the general Redis of the load stack first.
- Do not hide command output (`>/dev/null`) while a setup is still being checked.
- Do not write temporary files to `/tmp`; use the session's scratchpad.

## Sizing (how to turn the results into the answer)
Let R be redirects per second, h the cache hit ratio (a stated assumption; show 50%, 90%, 99%), `H` the measured hot maximum
on 4 API cores and `C` the measured cold maximum.
- API cores needed at ratio h: `R / (H/4)` for the hit share, and for the miss share the API work of a cold redirect (from the cold
  run's API CPU at its maximum). Write the arithmetic out, with the measured CPU figures.
- Postgres lookups per second: `R x (1 - h)`; compare with `C`. Say how many Postgres instances or read replicas that means, and that
  the connection pool (15 per worker) must be sized with the worker count.
- General Redis: 2 round trips per redirect, measured CPU at the hot maximum gives redirects per Redis instance; the number of
  instances for R follows (a single instance runs out first).
- Targets: 1 billion redirects a day = about 11,600/s average, about 35,000/s peak (the 3x peak is an assumption, say so);
  writes at 100 reads : 1 write = about 120/s average. Storage: bytes per row (140 measured with a short URL; add the average URL
  length) x 1 and 5 billion links, plus the index.
- Mark every assumption: linear scaling with cores (not tested), the 3x peak, the 100:1 ratio, h.

## What to deliver when the runs are done
1. Fill the Results section below (machine, one table per run, what broke first and why, the sizing).
2. Update the spec "Load targets" table with the measured bytes per row; reword its "about 500 bytes" sentence.
3. Ticket 18: tick the checklist, write the Result (runs made, results, breaks tried by hand, open points). Ticket 15: add the
   Redis-down proof. Findings that need a code change (for example the Postgres pool size) go to the ticket 18 Result as a list
   for a later ticket; do not fix them here.
4. **Break it by hand** (`.claude/rules/testing.md` step 4), then restore: for example set a threshold far too loose and see that
   the 8,000/s step still shows as failing in the table; feed the click check a wrong expected count and see `FAIL`.
5. `load/archive.sh lenovo-ubuntu-<date>` and commit these paths only: `docs/load-results/`, `docs/load-testing.md`, the spec,
   tickets 15 and 18, and any fix to `load/` or `docker-compose.load.yml`. Message: `test(load): add load test results and sizing`
   with `Ticket: 18` in the body, no attribution line. Push to `origin main`. The Creator then pulls on the Mac.
6. Tell the Creator in short: the hot and cold maximum, what broke first, the sizing answer, anything not tested and why.

## Results
_Not run yet. Machine: (write the CPU model, threads and RAM here)._
