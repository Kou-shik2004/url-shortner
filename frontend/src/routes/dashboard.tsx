import { createFileRoute } from "@tanstack/react-router"

import { requireSignedIn } from "@/auth/guards"
import { DashboardPage } from "@/components/dashboard-page"

export const Route = createFileRoute("/dashboard")({
  beforeLoad: requireSignedIn,
  component: DashboardPage,
})
