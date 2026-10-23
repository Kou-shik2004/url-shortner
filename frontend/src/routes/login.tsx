import { createFileRoute } from "@tanstack/react-router"

import { redirectIfSignedIn } from "@/auth/guards"
import { AuthPage } from "@/components/auth-page"

export const Route = createFileRoute("/login")({
  beforeLoad: redirectIfSignedIn,
  component: () => <AuthPage mode="login" />,
})
