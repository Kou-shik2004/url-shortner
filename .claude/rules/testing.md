# Testing rules

A test that cannot fail is worth nothing. The risk is confirmation bias: I write the code, then
write tests that repeat its logic, so a wrong function and its test agree with each other. These
rules exist to break that loop. A green run proves nothing; a test that fails when the code is
wrong proves something.

## Workflow for every ticket

The Creator does not read the tests (decided 2026-10-18). Nobody else checks them, so every step
below is mine to do and prove. No step may be skipped because "the tests pass".

1. From the ticket, the spec and the risk list below, write down the edge cases to cover. Ask the
   Creator only about business rules the spec does not settle, never about test details.
2. Build with the `/tdd` skill: one failing test, then the minimal code, repeat. Run each new
   test and see it fail before the code exists.
3. When the code is done, review it line by line. For every branch, boundary, input variant and
   failure path with no test, write one (failing first if the code is new).
4. Run `docker compose run --rm api mutmut run`, then `mutmut results`, and `mutmut show <name>`
   for each survivor. A survivor is a change to the code that no test noticed. For each one
   either add a test or write the reason no test is needed (for example: the change has no
   effect on behavior). There is no score target.
5. Prove the finished tests can fail: break the code in the way the ticket is most likely to go
   wrong (a wrong limit, a missing check, a swapped comparison), see the matching test fail, then
   restore the code. mutmut does this in bulk; do at least one by hand for the main rule too.
6. End the ticket summary with only what the Creator needs to decide or know: the mutmut result
   (killed / survived), each accepted survivor with its reason, rules the spec left open, and any
   part of the ticket I could not test and why. No test-by-test table; the Creator will not read it.

## Where expected values come from

- Expected values come from the spec, the ticket or a calculation done outside the app, as a
  literal. Never from an app constant (`links.ANONYMOUS_LIFETIME`), never by repeating the
  expression the code uses (`f"{base}/{code}"`), never from the response being tested
  (`expires_at` read from the create response to decide when a link is gone).
- A test needs a worked example: a known input with a known answer (a pinned Short Code, an
  exact 10 days, a literal URL). Shape checks alone (length, alphabet) pass for wrong code.
- Changing an existing test's expected value needs a stated reason in the ticket summary.
  Never change it just to turn a run green.

## Edge cases to think through, every time

- Boundaries: exactly at the limit, one past it (2048 and 2049 characters, Expiry minus one
  second, at Expiry, after).
- Input variants: case, trailing dot in a host, percent-encoding, IDN, empty, whitespace, wrong
  JSON type, a body that is not JSON.
- Both sides of every rule: inputs that must be accepted next to inputs that must be rejected.
- Every `except` branch and every fallback: make the failure really happen and check the result.
- Time: `time-machine` moves only Python's clock. Postgres `now()` and Redis expiry use real
  time, so test those paths by writing the past value into Postgres.
- Several records: the redirect for link A must not return link B's data.

## Risk list by area (add to it in each ticket)

- Destination URL: schemes, host spellings of this service's own domain, length limit,
  normalisation done by Pydantic.
- Short Code: alphabet, length, collision retry, case sensitivity, malformed codes never reach
  Postgres or the cache.
- Expiry and cache: exact moment, cache TTL, cold cache with an already-expired link, Redis
  failing on read and on write, "not found" marker.
- Click counting (ticket 07): lost or doubled counts across a flush, counts on expired links.
- Accounts and JWT (ticket 05): expired token, reused refresh token, another Account's link.
- Rate limiting (ticket 10): the exact request that crosses the limit, per IP and per Account,
  the client IP behind the Vercel proxy.
- Cleanup (ticket 09): only expired links go, never an Account's link.

## How tests run

- Real Postgres and Redis from Compose. Do not mock them. Simulating a failure that cannot be
  produced otherwise (an unreachable Redis, a refused write) is allowed and is not a mock.
- Use `pytest.mark.parametrize` for input tables, with accepted and rejected cases together.
- Every assertion checks a specific status code, header or body value. `is not None` and
  `!= 500` are not assertions.
- `mutmut` is an agent step, not a CI job: CI only reports and a slow job nobody reads helps no
  one. `mutants/` is generated and ignored by git, ruff, mypy, pytest and Docker.
