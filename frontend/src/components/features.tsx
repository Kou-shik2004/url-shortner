import {
  ChartLineUpIcon,
  CheckCircleIcon,
  ListIcon,
} from "@phosphor-icons/react"
import type { ComponentType } from "react"

import { strings } from "@/strings"

// Hovering a card makes it pop out: it rises, grows a little, lights its border and gets a shadow.
// With reduced motion it only lights its border (the movement is `motion-safe`). Nothing else on
// the page moves, and the cards hold no control, so there is nothing to focus (DESIGN.md).
// The hover belongs to the wrapper, which never moves: if the card itself listened, its bottom edge
// would rise away from a pointer resting on it, and the card would flicker.
function FeatureCard({
  icon: Icon,
  title,
  body,
}: {
  icon: ComponentType<{ "aria-hidden": boolean; className: string }>
  title: string
  body: string
}) {
  return (
    <div className="group">
      <article className="flex h-full flex-col gap-2 border bg-card p-6 group-hover:border-primary group-hover:bg-secondary group-hover:shadow-pop motion-safe:transition motion-safe:duration-200 motion-safe:group-hover:-translate-y-2 motion-safe:group-hover:scale-103">
        <div className="flex items-start gap-2">
          <span className="flex h-7 shrink-0 items-center">
            <Icon aria-hidden className="size-6 text-primary" />
          </span>
          <h3 className="text-lg font-semibold text-balance">{title}</h3>
        </div>
        <p className="text-muted-foreground">{body}</p>
      </article>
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
      <div className="grid gap-4 py-4 lg:grid-cols-3">
        <FeatureCard
          icon={CheckCircleIcon}
          title={text.anonymous.title}
          body={text.anonymous.body}
        />
        <FeatureCard
          icon={ListIcon}
          title={text.account.title}
          body={text.account.body}
        />
        <FeatureCard
          icon={ChartLineUpIcon}
          title={text.analytics.title}
          body={text.analytics.body}
        />
      </div>
    </section>
  )
}
