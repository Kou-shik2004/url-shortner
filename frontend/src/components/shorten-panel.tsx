import { useMutation } from "@tanstack/react-query"
import { useState } from "react"

import { createLinkApiV1UrlsPostMutation } from "@/client/@tanstack/react-query.gen"
import { ShortenForm } from "@/components/shorten-form"
import { ShortUrlResult } from "@/components/short-url-result"
import { TitledCard } from "@/components/titled-card"
import { describeShortenError } from "@/lib/api-error"
import { formatExpiry } from "@/lib/format"
import { useCopy } from "@/lib/use-copy"
import { strings } from "@/strings"

// The card where a Creator pastes a Long URL and gets a Short URL. It sends the Bearer token when
// signed in (the client does that), so the link then belongs to the Account and never expires.
export function ShortenPanel({ onCreated }: { onCreated?: () => void }) {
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
    shorten.mutate({ body: { url } }, { onSuccess: () => onCreated?.() })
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

  if (link) {
    return (
      <TitledCard title={strings.result.cardTitle}>
        <ShortUrlResult
          longUrl={link.destination_url}
          shortUrl={link.short_url}
          expiresOn={formatExpiry(link.expires_at)}
          copied={copied}
          copyFailed={copyFailed}
          onCopy={() => copy(link.short_url)}
          onShortenAnother={shortenAnother}
        />
      </TitledCard>
    )
  }
  return (
    <TitledCard title={strings.form.cardTitle}>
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
    </TitledCard>
  )
}
