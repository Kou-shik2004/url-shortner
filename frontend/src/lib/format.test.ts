import { describe, expect, it } from "vitest"

import { formatDay, formatExpiry, withoutScheme } from "./format"

// `npm test` runs with TZ=UTC, so these are the dates a Creator in UTC reads. The first input is
// a real `expires_at` of POST /api/v1/urls (microseconds and a Z, as FastAPI writes it).
describe("formatExpiry", () => {
  it.each([
    ["2026-11-02T16:23:24.236279Z", "2 November 2026 at 16:23"],
    ["2026-12-31T23:59:00Z", "31 December 2026 at 23:59"],
    ["2026-01-01T00:05:00Z", "1 January 2026 at 00:05"],
    ["2026-03-09T09:07:00Z", "9 March 2026 at 09:07"],
  ])("%s reads as %s", (iso, expected) => {
    expect(formatExpiry(iso)).toBe(expected)
  })

  it("is null for a link that never expires (an Account's link)", () => {
    expect(formatExpiry(null)).toBeNull()
  })
})

describe("formatDay", () => {
  it.each([
    ["2026-10-23T16:23:24.236279Z", "23 October 2026"],
    ["2026-01-01T00:05:00Z", "1 January 2026"],
    ["2026-12-31T23:59:00Z", "31 December 2026"],
  ])("%s reads as %s", (iso, expected) => {
    expect(formatDay(iso)).toBe(expected)
  })
})

describe("withoutScheme", () => {
  it.each([
    [
      "http://localhost:8000/api/v1/urls/jlcYVYa",
      "localhost:8000/api/v1/urls/jlcYVYa",
    ],
    ["https://shorty.example/Ab3dE9f", "shorty.example/Ab3dE9f"],
    // Only the start is cut: a scheme inside the path stays.
    ["https://shorty.example/https://x", "shorty.example/https://x"],
    ["shorty.example/Ab3dE9f", "shorty.example/Ab3dE9f"],
    // A scheme later in the text is not at the start, so it stays.
    ["shorty.example/go?to=https://x", "shorty.example/go?to=https://x"],
  ])("%s reads as %s", (url, expected) => {
    expect(withoutScheme(url)).toBe(expected)
  })
})
