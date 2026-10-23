import { useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, useNavigate } from "@tanstack/react-router"

import { endSession } from "@/auth/session"
import { forgetAccount } from "@/auth/forget-account"
import { useSession } from "@/auth/use-session"
import { logoutApiV1AuthLogoutPostMutation } from "@/client/@tanstack/react-query.gen"
import { Button, buttonVariants } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { strings } from "@/strings"

export function SiteHeader() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const { data: session } = useSession()
  const logout = useMutation({
    ...logoutApiV1AuthLogoutPostMutation(),
    onSuccess: async () => {
      endSession()
      // Leave first: a page that notices the lost session sends the visitor to Log in.
      await navigate({ to: "/" })
      forgetAccount(queryClient)
    },
  })

  return (
    <header className="border-b">
      <div className="mx-auto flex h-12 max-w-6xl items-center justify-between px-6">
        <Link to="/" className="text-base font-bold tracking-tight">
          {strings.appName}
        </Link>
        <nav
          aria-label="Main"
          className="flex items-center gap-6 text-sm font-semibold"
        >
          <Link
            to="/"
            hash="features"
            className="text-muted-foreground hover:text-foreground"
          >
            {strings.header.features}
          </Link>
          {session === null && (
            <>
              <Link
                to="/login"
                className="text-muted-foreground hover:text-foreground"
              >
                {strings.header.login}
              </Link>
              <Link
                to="/signup"
                className={cn(
                  buttonVariants({ variant: "outline", size: "sm" })
                )}
              >
                {strings.header.signup}
              </Link>
            </>
          )}
          {session && (
            <>
              <Link
                to="/dashboard"
                className="text-muted-foreground hover:text-foreground"
              >
                {strings.header.dashboard}
              </Link>
              <span className="hidden font-normal text-muted-foreground md:inline">
                {session.email}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={logout.isPending}
                onClick={() => logout.mutate({})}
              >
                {strings.header.logout}
              </Button>
            </>
          )}
        </nav>
      </div>
      <p
        role="status"
        className="mx-auto max-w-6xl px-6 pb-2 text-sm text-destructive empty:hidden"
      >
        {logout.isError ? strings.header.logoutFailed : ""}
      </p>
    </header>
  )
}
