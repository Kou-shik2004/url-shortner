import { describe, expect, it } from "vitest"

import { checkCredentials } from "./credentials"

// Sign-up is limited to 3 requests a minute and a rejected request counts, so obvious mistakes are
// caught on the page. The rules are the API's: password 8 to 128 characters (backend schemas/auth.py).
const PASSWORD_RULE = "Use a password of 8 to 128 characters."

describe("checkCredentials: sign up", () => {
  it("accepts a valid email and a password of exactly 8 and exactly 128 characters", () => {
    expect(
      checkCredentials("signup", "creator@example.com", "a".repeat(8))
    ).toEqual({})
    expect(
      checkCredentials("signup", "creator@example.com", "a".repeat(128))
    ).toEqual({})
  })

  it("rejects a password of 7 and of 129 characters", () => {
    expect(
      checkCredentials("signup", "creator@example.com", "a".repeat(7))
    ).toEqual({
      password: PASSWORD_RULE,
    })
    expect(
      checkCredentials("signup", "creator@example.com", "a".repeat(129))
    ).toEqual({
      password: PASSWORD_RULE,
    })
  })

  it("counts characters, not bytes: 8 emoji are a valid password", () => {
    expect(
      checkCredentials("signup", "creator@example.com", "😀".repeat(8))
    ).toEqual({})
  })

  it("a password of 100 emoji is valid: the server counts characters, JavaScript's length would say 200", () => {
    expect(
      checkCredentials("signup", "creator@example.com", "😀".repeat(100))
    ).toEqual({})
    expect(
      checkCredentials("signup", "creator@example.com", "😀".repeat(129))
    ).toEqual({
      password: PASSWORD_RULE,
    })
  })

  it("rejects an empty email (the browser has already removed spaces, <input type=email>)", () => {
    expect(checkCredentials("signup", "", "a".repeat(8))).toEqual({
      email: "Enter your email.",
    })
  })

  it("rejects an email without an @", () => {
    expect(checkCredentials("signup", "creator", "a".repeat(8))).toEqual({
      email: "Enter a valid email address.",
    })
  })

  it("reports the email and the password together", () => {
    expect(checkCredentials("signup", "", "")).toEqual({
      email: "Enter your email.",
      password: PASSWORD_RULE,
    })
  })
})

describe("checkCredentials: log in", () => {
  it("accepts any non-empty password, even a short one (the Account may be old)", () => {
    expect(checkCredentials("login", "creator@example.com", "x")).toEqual({})
  })

  it("asks for the password when it is empty", () => {
    expect(checkCredentials("login", "creator@example.com", "")).toEqual({
      password: "Enter your password.",
    })
  })

  it("asks for the email when it is empty, and for a valid one without an @", () => {
    expect(checkCredentials("login", "", "secret")).toEqual({
      email: "Enter your email.",
    })
    expect(checkCredentials("login", "creator", "secret")).toEqual({
      email: "Enter a valid email address.",
    })
  })
})
