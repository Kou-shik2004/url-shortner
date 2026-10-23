import { describe, expect, it } from "vitest"

import { ApiError, describeShortenError, toApiError } from "./api-error"

// Bodies and headers below are real answers of POST /api/v1/urls (checked against the running
// backend on 2026-10-24), not invented shapes.
const detail = (type: string, msg: string) => ({
  detail: [{ type, loc: ["body", "url"], msg }],
})

describe("toApiError", () => {
  it("keeps the status, the body and the Retry-After seconds of a failed response", () => {
    const body = { detail: "Too many requests" }
    const response = new Response(null, {
      status: 429,
      headers: { "Retry-After": "60" },
    })

    const error = toApiError(body, response)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 429, body, retryAfterSeconds: 60 })
  })

  it.each([
    ["no Retry-After header", undefined],
    ["a non-number", "soon"],
    ["zero", "0"],
    ["a negative number", "-5"],
    ["a decimal", "1.5"],
  ])("reads %s as no wait time", (_name, header) => {
    const response = new Response(null, {
      status: 429,
      headers: header === undefined ? {} : { "Retry-After": header },
    })

    expect(toApiError({}, response)).toMatchObject({ retryAfterSeconds: null })
  })

  it("leaves an error that has no response (the network failed) untouched", () => {
    const networkError = new TypeError("Failed to fetch")

    expect(toApiError(networkError, undefined)).toBe(networkError)
  })
})

describe("describeShortenError", () => {
  it.each([
    [
      "url_parsing",
      "Input should be a valid URL, relative URL without a base",
      "That is not a URL. Paste one that starts with http:// or https://.",
    ],
    [
      "url_scheme",
      "URL scheme should be 'http' or 'https'",
      "Only http:// and https:// URLs can be shortened.",
    ],
    [
      "url_too_long",
      "URL should have at most 2048 characters",
      "That URL is too long. The limit is 2048 characters.",
    ],
    [
      "value_error",
      "Value error, Destination URL must not point at this service",
      "That URL already points to this site. Paste a different one.",
    ],
  ])("422 %s is a field error in plain words", (type, msg, expected) => {
    const error = new ApiError(422, detail(type, msg), null)

    expect(describeShortenError(error)).toEqual({
      kind: "field",
      message: expected,
    })
  })

  it("422 with a type we do not know shows the API's own message instead of a wrong one", () => {
    const error = new ApiError(
      422,
      detail("something_new", "Input is odd"),
      null
    )

    expect(describeShortenError(error)).toEqual({
      kind: "field",
      message: "Input is odd",
    })
  })

  it("422 with a body that has no error list is a generic alert", () => {
    expect(
      describeShortenError(new ApiError(422, { detail: [] }, null))
    ).toEqual({
      kind: "alert",
      title: "Something went wrong",
      message: "The server could not shorten this URL. Try again in a moment.",
    })
    expect(
      describeShortenError(new ApiError(422, "not json", null))
    ).toMatchObject({
      kind: "alert",
      title: "Something went wrong",
    })
  })

  it.each([
    [42, "You have shortened too many URLs. Try again in 42 seconds."],
    [1, "You have shortened too many URLs. Try again in 1 second."],
    [60, "You have shortened too many URLs. Try again in 60 seconds."],
    [null, "You have shortened too many URLs. Wait a minute and try again."],
  ])(
    "429 with a wait of %s is an alert that says when to retry",
    (seconds, expected) => {
      const error = new ApiError(429, { detail: "Too many requests" }, seconds)

      expect(describeShortenError(error)).toEqual({
        kind: "alert",
        title: "Too many requests",
        message: expected,
      })
    }
  )

  it("a failed network request is a connection alert", () => {
    expect(describeShortenError(new TypeError("Failed to fetch"))).toEqual({
      kind: "alert",
      title: "Cannot reach the server",
      message: "Check your connection and try again.",
    })
  })

  it.each([500, 401, 404])("status %i is a generic alert", (status) => {
    expect(
      describeShortenError(new ApiError(status, { detail: "x" }, null))
    ).toEqual({
      kind: "alert",
      title: "Something went wrong",
      message: "The server could not shorten this URL. Try again in a moment.",
    })
  })
})
