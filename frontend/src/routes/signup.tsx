import { createFileRoute } from "@tanstack/react-router"

import { redirectIfSignedIn } from "@/auth/guards"
import { AuthPage } from "@/components/auth-page"
import { strings } from "@/strings"

export const Route = createFileRoute("/signup")({
  head: () => ({ meta: [{ title: strings.titles.signup }] }),
  beforeLoad: redirectIfSignedIn,
  component: () => <AuthPage mode="signup" />,
})
