import { describe, expect, it } from "vitest"

import { ApiError } from "./api-error"
import { describeAuthError } from "./auth-error"

// Bodies are real answers of /api/v1/auth/* (checked against the running backend on 2026-10-24).
const detail = (type: string, field: string, msg: string) => ({
  detail: [{ type, loc: ["body", field], msg }],
})

describe("describeAuthError", () => {
  it("409: the email is taken, said under the email field", () => {
    const error = new ApiError(
      409,
      { detail: "Email already registered" },
      null
    )

    expect(describeAuthError(error)).toEqual({
      kind: "field",
      field: "email",
      message: "An account with this email already exists. Log in instead.",
    })
  })

  it("401: wrong email or password, an alert (it does not say which one was wrong)", () => {
    const error = new ApiError(
      401,
      { detail: "Invalid email or password" },
      null
    )

    expect(describeAuthError(error)).toEqual({
      kind: "alert",
      title: "Could not log in",
      message: "The email or the password is wrong. Check them and try again.",
    })
  })

  it("422 on the email: asks for a valid email address", () => {
    const body = detail(
      "value_error",
      "email",
      "value is not a valid email address: An email address must have an @-sign."
    )

    expect(describeAuthError(new ApiError(422, body, null))).toEqual({
      kind: "field",
      field: "email",
      message: "Enter a valid email address.",
    })
  })

  it.each([
    ["string_too_short", "String should have at least 8 characters"],
    ["string_too_long", "String should have at most 128 characters"],
  ])("422 %s on the password: tells the allowed length", (type, msg) => {
    const body = detail(type, "password", msg)

    expect(describeAuthError(new ApiError(422, body, null))).toEqual({
      kind: "field",
      field: "password",
      message: "Use a password of 8 to 128 characters.",
    })
  })

  it("422 about something else is a generic alert", () => {
    const body = detail("something_new", "nickname", "odd")

    expect(describeAuthError(new ApiError(422, body, null))).toEqual({
      kind: "alert",
      title: "Something went wrong",
      message: "The server could not do this. Try again in a moment.",
    })
  })

  it.each([
    [30, "Try again in 30 seconds."],
    [1, "Try again in 1 second."],
    [null, "Wait a minute and try again."],
  ])("429 with a wait of %s tells when to retry", (seconds, expected) => {
    const error = new ApiError(429, { detail: "Too many requests" }, seconds)

    expect(describeAuthError(error)).toEqual({
      kind: "alert",
      title: "Too many attempts",
      message: expected,
    })
  })

  it("a failed network request is a connection alert", () => {
    expect(describeAuthError(new TypeError("Failed to fetch"))).toEqual({
      kind: "alert",
      title: "Cannot reach the server",
      message: "Check your connection and try again.",
    })
  })

  it.each([500, 503])("status %i is a generic alert", (status) => {
    expect(
      describeAuthError(new ApiError(status, { detail: "x" }, null))
    ).toMatchObject({
      kind: "alert",
      title: "Something went wrong",
    })
  })
})
