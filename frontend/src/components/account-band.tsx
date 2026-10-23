import { Link } from "@tanstack/react-router"

import { useSession } from "@/auth/use-session"
import { buttonVariants } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { strings } from "@/strings"

// An invitation for visitors; someone who is signed in already has an account.
export function AccountBand() {
  const { data: session } = useSession()
  if (session !== null) return null
  return (
    <section
      aria-labelledby="account-title"
      className="mx-auto w-full max-w-6xl px-6 py-12"
    >
      <div className="flex flex-col gap-6 border bg-card p-6 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-col gap-2">
          <h2 id="account-title" className="type-heading">
            {strings.account.title}
          </h2>
          <p className="max-w-prose text-muted-foreground">
            {strings.account.body}
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/signup" className={cn(buttonVariants({ size: "lg" }))}>
            {strings.header.signup}
          </Link>
          <Link
            to="/login"
            className={cn(buttonVariants({ variant: "outline", size: "lg" }))}
          >
            {strings.header.login}
          </Link>
        </div>
      </div>
    </section>
  )
}
