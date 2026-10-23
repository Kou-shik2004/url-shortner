import { client } from "@/client/client.gen"
import { toApiError } from "@/lib/api-error"

// Import once, before any request. Every failed request then throws an ApiError that carries the
// status and Retry-After, which the generated client would otherwise drop.
client.interceptors.error.use(toApiError)
