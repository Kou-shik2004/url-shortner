import type { QueryClient } from "@tanstack/react-query"
import { redirect } from "@tanstack/react-router"

import { sessionQueryOptions } from "./use-session"

type Context = { context: { queryClient: QueryClient } }

// Route guards (`beforeLoad`). The backend decides what an Account may see; these only spare a
// visitor a page that is no use to them.
export async function requireSignedIn({ context }: Context) {
  if (!(await context.queryClient.ensureQueryData(sessionQueryOptions)))
    throw redirect({ to: "/login" })
}

export async function redirectIfSignedIn({ context }: Context) {
  if (await context.queryClient.ensureQueryData(sessionQueryOptions))
    throw redirect({ to: "/dashboard" })
}
