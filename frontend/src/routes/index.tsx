import { createFileRoute } from "@tanstack/react-router"

import { ShortenPage } from "@/components/shorten-page"

export const Route = createFileRoute("/")({
  component: ShortenPage,
})
