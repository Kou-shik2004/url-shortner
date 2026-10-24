import { createFileRoute } from "@tanstack/react-router"

import { requireSignedIn } from "@/auth/guards"
import { DashboardPage } from "@/components/dashboard-page"
import { strings } from "@/strings"

export const Route = createFileRoute("/dashboard")({
  head: () => ({ meta: [{ title: strings.titles.dashboard }] }),
  beforeLoad: requireSignedIn,
  component: DashboardPage,
})
