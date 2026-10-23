import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import {
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router"
import { render } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import type { ReactNode } from "react"

import { forgetAccountWhenSessionIsLost } from "@/auth/forget-account"
import { sessionQueryOptions } from "@/auth/use-session"
import type { Session } from "@/auth/session"

// Renders `ui` inside a real router (memory history) and query client, with the app's page paths
// as empty routes so links resolve. `session` is what the app knows about who is signed in:
// a Session, null (signed out), or "unknown" (not asked yet: the app loads it itself).
export async function renderInApp(
  ui: ReactNode,
  session: Session | null | "unknown" = null
) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  forgetAccountWhenSessionIsLost(queryClient)
  if (session !== "unknown")
    queryClient.setQueryData(sessionQueryOptions.queryKey, session)
  const rootRoute = createRootRoute({ component: () => <>{ui}</> })
  const pages = ["/", "/login", "/signup", "/dashboard"].map((path) =>
    createRoute({
      getParentRoute: () => rootRoute,
      path,
      component: () => null,
    })
  )
  const router = createRouter({
    routeTree: rootRoute.addChildren(pages),
    history: createMemoryHistory({ initialEntries: ["/"] }),
  })
  await router.load()
  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  )
  return { user: userEvent.setup(), queryClient, router }
}
