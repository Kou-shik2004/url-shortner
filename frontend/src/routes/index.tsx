import { createFileRoute } from "@tanstack/react-router"

import { AccountBand } from "@/components/account-band"
import { Features } from "@/components/features"
import { ShortenPage } from "@/components/shorten-page"

export const Route = createFileRoute("/")({
  component: () => (
    <main>
      <ShortenPage />
      <Features />
      <AccountBand />
    </main>
  ),
})
