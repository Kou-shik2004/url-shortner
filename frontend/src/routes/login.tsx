import { createFileRoute } from "@tanstack/react-router"

import { redirectIfSignedIn } from "@/auth/guards"
import { AuthPage } from "@/components/auth-page"
import { strings } from "@/strings"

export const Route = createFileRoute("/login")({
  head: () => ({ meta: [{ title: strings.titles.login }] }),
  beforeLoad: redirectIfSignedIn,
  component: () => <AuthPage mode="login" />,
})
