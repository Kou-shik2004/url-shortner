import type { QueryClient } from "@tanstack/react-query"

import { onSessionLost } from "./session"
import { sessionQueryOptions } from "./use-session"

// Signed out: nobody is signed in, and what was loaded for the Account (its links) must not stay
// in memory. Used by Log out and when a refresh is refused in the middle of use.
export function forgetAccount(queryClient: QueryClient) {
  const sessionKey = sessionQueryOptions.queryKey[0]
  queryClient.removeQueries({
    predicate: (query) => query.queryKey[0] !== sessionKey,
  })
  queryClient.setQueryData(sessionQueryOptions.queryKey, null)
}

// Call once when the app starts (and in tests that need the same behaviour).
export function forgetAccountWhenSessionIsLost(queryClient: QueryClient) {
  onSessionLost(() => forgetAccount(queryClient))
}
