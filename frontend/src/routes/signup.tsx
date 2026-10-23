import { createFileRoute } from "@tanstack/react-router"

import { redirectIfSignedIn } from "@/auth/guards"
import { AuthPage } from "@/components/auth-page"

export const Route = createFileRoute("/signup")({
  beforeLoad: redirectIfSignedIn,
  component: () => <AuthPage mode="signup" />,
})
