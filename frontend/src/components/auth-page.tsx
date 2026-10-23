import { Link, useNavigate } from "@tanstack/react-router"

import { AuthForm } from "@/components/auth-form"
import { TitledCard } from "@/components/titled-card"
import { strings } from "@/strings"

// The Log in and Sign up pages: one card with the form, and a link to the other page.
export function AuthPage({ mode }: { mode: "login" | "signup" }) {
  const navigate = useNavigate()
  const text = strings.auth[mode]
  return (
    <main className="mx-auto flex w-full max-w-6xl justify-center px-6 py-12">
      <div className="w-full max-w-md">
        <TitledCard title={text.title} level={1}>
          <div className="flex flex-col gap-6">
            <AuthForm
              mode={mode}
              onSignedIn={() => navigate({ to: "/dashboard" })}
            />
            <p className="text-sm text-muted-foreground">
              {text.switchPrompt}{" "}
              <Link
                to={mode === "login" ? "/signup" : "/login"}
                className="font-semibold text-primary underline-offset-4 hover:underline"
              >
                {text.switchLink}
              </Link>
            </p>
          </div>
        </TitledCard>
      </div>
    </main>
  )
}
