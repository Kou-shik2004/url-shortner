import { client } from "@/client/client.gen"
import { refreshSession } from "@/auth/session"
import { getAccessToken } from "@/auth/token"
import { toApiError } from "@/lib/api-error"

// Import once, before any request.

// Every failed request throws an ApiError that carries the status and Retry-After, which the
// generated client would otherwise drop.
client.interceptors.error.use(toApiError)

// A request that was refused (401) while we were signed in gets one silent refresh and one retry.
// A request's body can be sent only once, so a copy is kept before it goes out.
const copies = new WeakMap<Request, Request>()
client.interceptors.request.use((request) => {
  // Only a signed-in request can be repeated after a refresh.
  if (request.headers.has("Authorization")) copies.set(request, request.clone())
  return request
})
client.interceptors.response.use(async (response, request) => {
  // Only a request that was sent with a token has a copy; one sent without (signed out, or a
  // wrong-password login) is not repeated even if someone signed in while it was on its way.
  const retry = copies.get(request)
  if (response.status !== 401 || !retry) return response
  // Another request may have refreshed the token while this one was on its way.
  const sentToken = request.headers.get("Authorization")
  const current = getAccessToken()
  const refreshed =
    sentToken !== `Bearer ${current}`
      ? current !== undefined
      : await refreshSession()
  if (!refreshed) return response
  retry.headers.set("Authorization", `Bearer ${getAccessToken()}`)
  // The same fetch the client used for the first try.
  return (client.getConfig().fetch ?? globalThis.fetch)(retry)
})
