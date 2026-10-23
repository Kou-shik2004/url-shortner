import type { HttpValidationError } from "@/client"
import { strings } from "@/strings"
import { ApiError } from "./api-error"

export type AuthProblem =
  | { kind: "field"; field: "email" | "password"; message: string }
  | { kind: "alert"; title: string; message: string }

const text = strings.auth

const GENERIC: AuthProblem = { kind: "alert", ...text.alerts.generic }

// Which field a 422 is about: the last part of Pydantic's `loc` (["body", "email"]).
function firstValidationError(body: unknown) {
  if (typeof body !== "object" || body === null) return undefined
  const { detail } = body as HttpValidationError
  return Array.isArray(detail) ? detail[0] : undefined
}

export function describeAuthError(error: unknown): AuthProblem {
  if (error instanceof ApiError) {
    if (error.status === 409) {
      return {
        kind: "field",
        field: "email",
        message: text.fieldErrors.emailTaken,
      }
    }
    if (error.status === 401)
      return { kind: "alert", ...text.alerts.loginFailed }
    if (error.status === 429) {
      return {
        kind: "alert",
        title: text.alerts.rateLimited.title,
        message: text.alerts.rateLimited.message(error.retryAfterSeconds),
      }
    }
    if (error.status === 422) {
      const field = firstValidationError(error.body)?.loc.at(-1)
      if (field === "email") {
        return { kind: "field", field, message: text.fieldErrors.emailInvalid }
      }
      if (field === "password") {
        return { kind: "field", field, message: text.fieldErrors.passwordRule }
      }
    }
    return GENERIC
  }
  if (error instanceof TypeError) {
    return {
      kind: "alert",
      title: strings.alerts.network.title,
      message: strings.alerts.network.message,
    }
  }
  return GENERIC
}
