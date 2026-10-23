import {
  ArrowDownIcon,
  ArrowRightIcon,
  InfinityIcon,
} from "@phosphor-icons/react"
import type { ReactNode } from "react"

import { cn } from "@/lib/utils"
import { strings } from "@/strings"

const DAYS = Array.from({ length: 10 }, (_, index) => index + 1)

// A card of the grid: the words on top, a small picture of the feature below a divider. The
// picture is plain text and lines, not boxes: a card never holds another card (DESIGN.md).
function FeatureCard({
  title,
  body,
  className,
  children,
}: {
  title: string
  body: string
  className?: string
  children: ReactNode
}) {
  return (
    <article
      className={cn("flex flex-col gap-6 border bg-card p-6", className)}
    >
      <div className="flex flex-col gap-2">
        <h3 className="text-base font-semibold">{title}</h3>
        <p className="text-muted-foreground">{body}</p>
      </div>
      <div className="mt-auto flex flex-col gap-2 border-t pt-4">
        {children}
      </div>
    </article>
  )
}

function Example({ children }: { children: ReactNode }) {
  return <span className="text-sm text-muted-foreground">{children}</span>
}

function Sample({
  caption,
  children,
}: {
  caption: string
  children: ReactNode
}) {
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-1">
      <span className="text-sm text-muted-foreground">{caption}</span>
      <span className="truncate font-mono">{children}</span>
    </div>
  )
}

export function Features() {
  const text = strings.features
  return (
    <section
      id="features"
      aria-labelledby="features-title"
      className="mx-auto w-full max-w-6xl px-6 py-12"
    >
      <h2 id="features-title" className="mb-6 type-heading">
        {text.title}
      </h2>
      <div className="grid gap-4 lg:grid-cols-3">
        <FeatureCard
          title={text.shortUrl.title}
          body={text.shortUrl.body}
          className="lg:col-span-2"
        >
          <Example>{text.example}</Example>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
            <Sample caption={text.shortUrl.longCaption}>
              {text.shortUrl.sampleLong}
            </Sample>
            <ArrowRightIcon
              aria-hidden
              className="hidden shrink-0 text-muted-foreground sm:block"
            />
            <ArrowDownIcon
              aria-hidden
              className="shrink-0 text-muted-foreground sm:hidden"
            />
            <Sample caption={text.shortUrl.shortCaption}>
              /
              <span className="bg-secondary px-1 font-semibold">
                {text.shortUrl.sampleCode}
              </span>
            </Sample>
          </div>
        </FeatureCard>

        <FeatureCard title={text.anonymous.title} body={text.anonymous.body}>
          <div
            role="img"
            aria-label={text.anonymous.timelineLabel}
            className="grid grid-cols-10 gap-1"
          >
            {DAYS.map((day) => (
              <span
                key={day}
                data-day={day}
                className={cn(
                  "h-2",
                  day === 10 ? "bg-muted-foreground" : "bg-foreground"
                )}
              />
            ))}
          </div>
          <div
            aria-hidden
            className="flex justify-between text-sm text-muted-foreground"
          >
            <span>{text.anonymous.first}</span>
            <span>{text.anonymous.last}</span>
          </div>
        </FeatureCard>

        <FeatureCard title={text.account.title} body={text.account.body}>
          <span className="inline-flex w-fit items-center gap-2 text-sm font-semibold">
            <InfinityIcon aria-hidden />
            {text.account.badge}
          </span>
        </FeatureCard>

        <FeatureCard title={text.clicks.title} body={text.clicks.body}>
          <Example>{text.example}</Example>
          <div className="flex items-center justify-between gap-4 font-mono">
            <span>/{text.clicks.sampleCode}</span>
            <span>
              <span className="font-semibold">{text.clicks.sampleCount}</span>{" "}
              {text.clicks.unit}
            </span>
          </div>
        </FeatureCard>

        <FeatureCard title={text.fast.title} body={text.fast.body}>
          <span className="text-sm">{text.fast.visit}</span>
          <ArrowDownIcon aria-hidden className="text-muted-foreground" />
          <span className="text-sm">{text.fast.redirect}</span>
        </FeatureCard>
      </div>
    </section>
  )
}
