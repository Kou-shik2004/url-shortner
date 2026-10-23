import { useQueryClient } from "@tanstack/react-query"
import { useNavigate } from "@tanstack/react-router"
import { useEffect } from "react"

import { useSession } from "@/auth/use-session"

import { listLinksApiV1UrlsGetQueryKey } from "@/client/@tanstack/react-query.gen"
import { LinksList } from "@/components/links-list"
import { ShortenPanel } from "@/components/shorten-panel"
import { strings } from "@/strings"

// A signed-in Account's page: make a short URL (it never expires) and see all of them.
export function DashboardPage() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const { data: session } = useSession()
  // The route guard runs when the page is opened; this covers the session being lost while it is open.
  useEffect(() => {
    if (session === null) void navigate({ to: "/login" })
  }, [session, navigate])
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-12 px-6 py-12">
      <section className="grid items-center gap-12 lg:grid-cols-2">
        <div className="flex flex-col gap-4">
          <h1 className="type-heading">{strings.dashboard.title}</h1>
          <p className="max-w-prose text-muted-foreground">
            {strings.dashboard.intro}
          </p>
        </div>
        <div className="flex lg:justify-end">
          {/* A new link shows up in the list below. */}
          <ShortenPanel
            onCreated={() =>
              queryClient.invalidateQueries({
                queryKey: listLinksApiV1UrlsGetQueryKey(),
              })
            }
          />
        </div>
      </section>
      <section aria-labelledby="links-title" className="flex flex-col gap-4">
        <h2 id="links-title" className="text-base font-semibold">
          {strings.dashboard.listTitle}
        </h2>
        <LinksList />
      </section>
    </main>
  )
}
