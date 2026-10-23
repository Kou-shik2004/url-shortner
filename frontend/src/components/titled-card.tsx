import type { ReactNode } from "react"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

// The card of the page (DESIGN.md): the form, the result and the login form each live in one.
// Its title is a heading of the level the page needs (the page's own h1 may be elsewhere).
export function TitledCard({
  title,
  level = 2,
  children,
}: {
  title: string
  level?: 1 | 2 | 3
  children: ReactNode
}) {
  return (
    <Card className="w-full max-w-xl">
      <CardHeader>
        <CardTitle className="text-base" role="heading" aria-level={level}>
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}
