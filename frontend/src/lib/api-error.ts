import type { HttpValidationError } from "@/client"
import { strings } from "@/strings"

// What the Hey API client throws for a failed request, after `toApiError` ran as its error
// interceptor (src/api.ts). The client alone throws only the response body and drops the
// status and headers, which the 422 and 429 messages need.
export class ApiError extends Error {
  status: number
  body: unknown
  retryAfterSeconds: number | null

  constructor(status: number, body: unknown, retryAfterSeconds: number | null) {
    super(`The API answered ${status}`)
    this.status = status
    this.body = body
    this.retryAfterSeconds = retryAfterSeconds
  }
}

// The API sends Retry-After as whole seconds (backend exceptions/ratelimit.py).
const WHOLE_SECONDS = /^[1-9]\d*$/

export function toApiError(
  error: unknown,
  response: Response | undefined
): unknown {
  // No response means fetch itself failed (a TypeError); nothing to add.
  if (!response) return error
  const header = response.headers.get("Retry-After")
  const seconds =
    header !== null && WHOLE_SECONDS.test(header) ? Number(header) : null
  return new ApiError(response.status, error, seconds)
}

export type ShortenProblem =
  | { kind: "field"; message: string }
  | { kind: "alert"; title: string; message: string }

// Pydantic's error `type` for the Destination URL rules (backend schemas/link.py). `value_error`
// is the own-domain rule: it is the only custom validator on this field.
const FIELD_ERRORS: Record<string, string> = {
  url_parsing: strings.fieldErrors.notAUrl,
  url_scheme: strings.fieldErrors.scheme,
  url_too_long: strings.fieldErrors.tooLong,
  value_error: strings.fieldErrors.ownDomain,
}

const GENERIC: ShortenProblem = {
  kind: "alert",
  title: strings.alerts.generic.title,
  message: strings.alerts.generic.message,
}

function firstValidationError(body: unknown) {
  if (typeof body !== "object" || body === null) return undefined
  const { detail } = body as HttpValidationError
  return Array.isArray(detail) ? detail[0] : undefined
}

export function describeShortenError(error: unknown): ShortenProblem {
  if (error instanceof ApiError) {
    if (error.status === 422) {
      const first = firstValidationError(error.body)
      // An error type we do not know shows the API's own message rather than a wrong one.
      if (first)
        return { kind: "field", message: FIELD_ERRORS[first.type] ?? first.msg }
    }
    if (error.status === 429) {
      return {
        kind: "alert",
        title: strings.alerts.rateLimited.title,
        message: strings.alerts.rateLimited.message(error.retryAfterSeconds),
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
