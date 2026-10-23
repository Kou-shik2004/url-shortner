import { ShortenPanel } from "@/components/shorten-panel"
import { useSession } from "@/auth/use-session"
import { strings } from "@/strings"

// The top of the home page: what the service does on the left, the form on the right.
export function ShortenPage() {
  const { data: session } = useSession()
  return (
    <section className="mx-auto grid w-full max-w-6xl items-center gap-12 px-6 py-12 lg:grid-cols-2">
      <div className="flex flex-col gap-4">
        <h1 className="type-display">{strings.hero.title}</h1>
        <p className="max-w-prose text-base text-pretty text-muted-foreground">
          {session ? strings.hero.bodySignedIn : strings.hero.body}
        </p>
      </div>
      <div className="flex lg:justify-end">
        <ShortenPanel />
      </div>
    </section>
  )
}
