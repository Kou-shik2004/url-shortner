import { useMutation } from "@tanstack/react-query"
import { useState } from "react"

import { createLinkApiV1UrlsPostMutation } from "@/client/@tanstack/react-query.gen"
import { ShortenCard } from "@/components/shorten-card"
import { ShortenForm } from "@/components/shorten-form"
import { ShortUrlResult } from "@/components/short-url-result"
import { describeShortenError } from "@/lib/api-error"
import { formatExpiry } from "@/lib/format"
import { useCopy } from "@/lib/use-copy"
import { strings } from "@/strings"

export function ShortenPage() {
  const shorten = useMutation(createLinkApiV1UrlsPostMutation())
  const [value, setValue] = useState("")
  const [emptyError, setEmptyError] = useState(false)
  const { copied, failed: copyFailed, copy, reset: resetCopy } = useCopy()

  const problem = shorten.isError
    ? describeShortenError(shorten.error)
    : undefined
  const link = shorten.data

  function submit() {
    // Pasted URLs often carry spaces or a newline at the end.
    const url = value.trim()
    if (url === "") {
      setEmptyError(true)
      return
    }
    shorten.mutate({ body: { url } })
  }

  function edit(next: string) {
    setValue(next)
    setEmptyError(false)
    // An error belongs to the URL that caused it; editing starts a new attempt.
    if (shorten.isError) shorten.reset()
  }

  function shortenAnother() {
    shorten.reset()
    resetCopy()
    setValue("")
  }

  return (
    <main className="mx-auto grid w-full max-w-6xl flex-1 items-center gap-12 px-6 py-12 lg:grid-cols-2">
      <div className="flex flex-col gap-4">
        <h1 className="type-display">{strings.hero.title}</h1>
        <p className="max-w-prose text-base text-pretty text-muted-foreground">
          {strings.hero.body}
        </p>
      </div>
      <div className="flex lg:justify-end">
        {link ? (
          <ShortenCard title={strings.result.cardTitle}>
            <ShortUrlResult
              longUrl={link.destination_url}
              shortUrl={link.short_url}
              expiresOn={formatExpiry(link.expires_at)}
              copied={copied}
              copyFailed={copyFailed}
              onCopy={() => copy(link.short_url)}
              onShortenAnother={shortenAnother}
            />
          </ShortenCard>
        ) : (
          <ShortenCard title={strings.form.cardTitle}>
            <ShortenForm
              value={value}
              onValueChange={edit}
              onSubmit={submit}
              pending={shorten.isPending}
              fieldError={
                emptyError
                  ? strings.fieldErrors.empty
                  : problem?.kind === "field"
                    ? problem.message
                    : undefined
              }
              alert={problem?.kind === "alert" ? problem : undefined}
            />
          </ShortenCard>
        )}
      </div>
    </main>
  )
}
