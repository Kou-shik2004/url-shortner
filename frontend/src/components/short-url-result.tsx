import { ArrowSquareOutIcon, CheckIcon, CopyIcon } from "@phosphor-icons/react"

import { Button, buttonVariants } from "@/components/ui/button"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"
import { cn } from "@/lib/utils"
import { strings } from "@/strings"

type ShortUrlResultProps = {
  longUrl: string
  shortUrl: string
  // The Expiry as the date and time the Creator reads ("2 November 2026 at 16:23"); null for an Account's link.
  expiresOn: string | null
  copied: boolean
  // The browser refused to write to the clipboard.
  copyFailed: boolean
  onCopy: () => void
  onShortenAnother: () => void
}

export function ShortUrlResult({
  longUrl,
  shortUrl,
  expiresOn,
  copied,
  copyFailed,
  onCopy,
  onShortenAnother,
}: ShortUrlResultProps) {
  const CopyStateIcon = copied ? CheckIcon : CopyIcon
  return (
    <FieldGroup>
      <Field>
        <FieldLabel htmlFor="result-long-url">
          {strings.result.longUrlLabel}
        </FieldLabel>
        <Input
          id="result-long-url"
          className="font-mono"
          readOnly
          value={longUrl}
        />
      </Field>
      <Field>
        <FieldLabel htmlFor="result-short-url">
          {strings.result.shortUrlLabel}
        </FieldLabel>
        <InputGroup>
          <InputGroupInput
            id="result-short-url"
            autoFocus
            className="font-mono"
            readOnly
            value={shortUrl}
            onFocus={(event) => event.currentTarget.select()}
          />
          <InputGroupAddon align="inline-end">
            <InputGroupButton
              size="icon-sm"
              aria-label={strings.result.copyIconLabel}
              onClick={onCopy}
            >
              <CopyStateIcon />
            </InputGroupButton>
          </InputGroupAddon>
        </InputGroup>
        <p className="text-sm text-muted-foreground">
          {expiresOn === null
            ? strings.result.neverExpires
            : strings.result.expires(expiresOn)}
        </p>
      </Field>
      <div className="grid grid-cols-2 gap-2">
        <a
          // cn (tailwind-merge) lets border-input win over the border-transparent in buttonVariants.
          className={cn(buttonVariants({ variant: "outline" }))}
          href={shortUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          <ArrowSquareOutIcon data-icon="inline-start" />
          {strings.result.visit}
        </a>
        <Button variant="outline" onClick={onCopy}>
          <CopyStateIcon data-icon="inline-start" />
          {copied ? strings.result.copied : strings.result.copy}
        </Button>
      </div>
      {copyFailed && (
        <p role="alert" className="text-sm text-destructive">
          {strings.result.copyFailed}
        </p>
      )}
      <Button size="lg" onClick={onShortenAnother}>
        {strings.result.another}
      </Button>
      <span role="status" className="sr-only">
        {copied ? strings.result.copiedAnnouncement : ""}
      </span>
    </FieldGroup>
  )
}
