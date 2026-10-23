import { queryOptions, useQuery } from "@tanstack/react-query"

import { loadSession } from "./session"

// Who is signed in (null: nobody). Loaded once when the app opens, by asking for a new access
// token with the refresh cookie; login, sign-up and logout then write the answer here directly.
// `retry: false`: a failed refresh already means "signed out", asking again would not change it.
export const sessionQueryOptions = queryOptions({
  queryKey: ["session"],
  queryFn: loadSession,
  staleTime: Infinity,
  retry: false,
})

export function useSession() {
  return useQuery(sessionQueryOptions)
}
