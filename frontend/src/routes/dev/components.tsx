import { createFileRoute, notFound } from "@tanstack/react-router"
import type { ReactNode } from "react"

import { ShortenCard } from "@/components/shorten-card"
import { ShortenForm } from "@/components/shorten-form"
import { ShortUrlResult } from "@/components/short-url-result"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"
import { Spinner } from "@/components/ui/spinner"
import { ColorPair } from "@/dev/color-pair"
import { previewState, StateMatrix } from "@/dev/state-matrix"
import { strings } from "@/strings"
import { CopyIcon, WarningCircleIcon } from "@phosphor-icons/react"

// The component index: every component of the Shorten page in every state, with the real
// components. It is the visual reference the Creator approves once, and the screenshot baseline.
// Development only: a production build answers 404.
export const Route = createFileRoute("/dev/components")({
  beforeLoad: () => {
    if (!import.meta.env.DEV) throw notFound()
  },
  component: ComponentIndex,
})

const noop = () => {}
const LONG_URL = "https://en.wikipedia.org/wiki/Hedy_Lamarr"
const SHORT_URL = "http://localhost:8000/api/v1/urls/jlcYVYa"

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-6">
      <h2 className="border-b pb-2 text-xl font-bold">{title}</h2>
      {children}
    </section>
  )
}

function Specimen({
  caption,
  children,
}: {
  caption: string
  children: ReactNode
}) {
  return (
    <div className="flex flex-col gap-2">
      <span className="font-mono text-xs text-muted-foreground">{caption}</span>
      {children}
    </div>
  )
}

function ComponentIndex() {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-12 px-6 py-12">
      <header className="flex flex-col gap-2">
        <h1 className="type-display">Component index</h1>
        <p className="text-muted-foreground">
          Every component of the Shorten page in every state. Development only.
        </p>
      </header>

      <Section title="Colors (measured on this page)">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <ColorPair
            name="Text on page"
            background="background"
            foreground="foreground"
          />
          <ColorPair
            name="Text on card"
            background="card"
            foreground="card-foreground"
          />
          <ColorPair
            name="Muted text on card"
            background="card"
            foreground="muted-foreground"
          />
          <ColorPair
            name="Muted text on page"
            background="background"
            foreground="muted-foreground"
          />
          <ColorPair
            name="Button text on amber"
            background="primary"
            foreground="primary-foreground"
          />
          <ColorPair
            name="Amber link on card"
            background="card"
            foreground="primary"
          />
          <ColorPair
            name="Error text on card"
            background="card"
            foreground="destructive"
          />
          <ColorPair
            name="Field edge on card (needs 3:1)"
            background="card"
            foreground="input"
          />
        </div>
      </Section>

      <Section title="Type">
        <div className="flex flex-col gap-4">
          <Specimen caption="display: Schibsted Grotesk 700, the page heading">
            <p className="type-display">{strings.hero.title}</p>
          </Specimen>
          <Specimen caption="body: 16px">
            <p>{strings.hero.body}</p>
          </Specimen>
          <Specimen caption="label: 14px, 600">
            <p className="text-sm font-semibold">{strings.form.longUrlLabel}</p>
          </Specimen>
          <Specimen caption="url: JetBrains Mono">
            <p className="font-mono">{SHORT_URL}</p>
          </Specimen>
        </div>
      </Section>

      <Section title="Button">
        <StateMatrix
          rows={["primary", "primary large", "outline"] as const}
          states={["default", "hover", "focus", "active", "disabled"]}
          render={(row, state) => (
            <Button
              variant={row === "outline" ? "outline" : "default"}
              size={row === "primary large" ? "lg" : "default"}
              {...previewState(state)}
            >
              {row === "primary large"
                ? strings.result.another
                : strings.form.submit}
            </Button>
          )}
        />
        <div className="flex flex-wrap items-center gap-4">
          <Specimen caption="loading (submitting)">
            <Button disabled>
              <Spinner data-icon="inline-start" />
              {strings.form.submitting}
            </Button>
          </Specimen>
        </div>
      </Section>

      <Section title="Field">
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          <Specimen caption="empty">
            <Field>
              <FieldLabel htmlFor="f-empty">
                {strings.form.longUrlLabel}
              </FieldLabel>
              <Input
                id="f-empty"
                className="font-mono"
                placeholder={strings.form.placeholder}
              />
            </Field>
          </Specimen>
          <Specimen caption="focus">
            <Field>
              <FieldLabel htmlFor="f-focus">
                {strings.form.longUrlLabel}
              </FieldLabel>
              <Input
                id="f-focus"
                className="font-mono"
                data-preview="focus"
                placeholder={strings.form.placeholder}
              />
            </Field>
          </Specimen>
          <Specimen caption="filled">
            <Field>
              <FieldLabel htmlFor="f-filled">
                {strings.form.longUrlLabel}
              </FieldLabel>
              <Input
                id="f-filled"
                className="font-mono"
                defaultValue={LONG_URL}
              />
            </Field>
          </Specimen>
          <Specimen caption="invalid (422)">
            <Field data-invalid>
              <FieldLabel htmlFor="f-invalid">
                {strings.form.longUrlLabel}
              </FieldLabel>
              <Input
                id="f-invalid"
                className="font-mono"
                defaultValue="not a url"
                aria-invalid
              />
              <FieldError>{strings.fieldErrors.notAUrl}</FieldError>
            </Field>
          </Specimen>
          <Specimen caption="disabled">
            <Field data-disabled>
              <FieldLabel htmlFor="f-disabled">
                {strings.form.longUrlLabel}
              </FieldLabel>
              <Input
                id="f-disabled"
                className="font-mono"
                defaultValue={LONG_URL}
                disabled
              />
            </Field>
          </Specimen>
          <Specimen caption="read-only with copy button (Short URL)">
            <Field>
              <FieldLabel htmlFor="f-short">
                {strings.result.shortUrlLabel}
              </FieldLabel>
              <InputGroup>
                <InputGroupInput
                  id="f-short"
                  className="font-mono"
                  readOnly
                  value={SHORT_URL}
                />
                <InputGroupAddon align="inline-end">
                  <InputGroupButton
                    size="icon-sm"
                    aria-label={strings.result.copyIconLabel}
                  >
                    <CopyIcon />
                  </InputGroupButton>
                </InputGroupAddon>
              </InputGroup>
            </Field>
          </Specimen>
        </div>
      </Section>

      <Section title="Alert">
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          {[
            [
              "429 with wait time",
              strings.alerts.rateLimited.title,
              strings.alerts.rateLimited.message(42),
            ],
            [
              "429 without Retry-After",
              strings.alerts.rateLimited.title,
              strings.alerts.rateLimited.message(null),
            ],
            [
              "network error",
              strings.alerts.network.title,
              strings.alerts.network.message,
            ],
            [
              "server error",
              strings.alerts.generic.title,
              strings.alerts.generic.message,
            ],
          ].map(([caption, title, message]) => (
            <Specimen key={caption} caption={caption}>
              <Alert variant="destructive">
                <WarningCircleIcon />
                <AlertTitle>{title}</AlertTitle>
                <AlertDescription>{message}</AlertDescription>
              </Alert>
            </Specimen>
          ))}
        </div>
      </Section>

      <Section title="Form, in the card">
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          <Specimen caption="idle">
            <ShortenCard title={strings.form.cardTitle}>
              <ShortenForm
                value=""
                onValueChange={noop}
                onSubmit={noop}
                pending={false}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="filled">
            <ShortenCard title={strings.form.cardTitle}>
              <ShortenForm
                value={LONG_URL}
                onValueChange={noop}
                onSubmit={noop}
                pending={false}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="submitting">
            <ShortenCard title={strings.form.cardTitle}>
              <ShortenForm
                value={LONG_URL}
                onValueChange={noop}
                onSubmit={noop}
                pending
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="422: not a URL">
            <ShortenCard title={strings.form.cardTitle}>
              <ShortenForm
                value="not a url"
                onValueChange={noop}
                onSubmit={noop}
                pending={false}
                fieldError={strings.fieldErrors.notAUrl}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="429: too many requests">
            <ShortenCard title={strings.form.cardTitle}>
              <ShortenForm
                value={LONG_URL}
                onValueChange={noop}
                onSubmit={noop}
                pending={false}
                alert={{
                  title: strings.alerts.rateLimited.title,
                  message: strings.alerts.rateLimited.message(42),
                }}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="network error">
            <ShortenCard title={strings.form.cardTitle}>
              <ShortenForm
                value={LONG_URL}
                onValueChange={noop}
                onSubmit={noop}
                pending={false}
                alert={{
                  title: strings.alerts.network.title,
                  message: strings.alerts.network.message,
                }}
              />
            </ShortenCard>
          </Specimen>
        </div>
      </Section>

      <Section title="Result, in the card">
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          <Specimen caption="anonymous link, with Expiry">
            <ShortenCard title={strings.result.cardTitle}>
              <ShortUrlResult
                longUrl={LONG_URL}
                shortUrl={SHORT_URL}
                expiresOn="2 November 2026 at 16:23"
                copied={false}
                copyFailed={false}
                onCopy={noop}
                onShortenAnother={noop}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="copied">
            <ShortenCard title={strings.result.cardTitle}>
              <ShortUrlResult
                longUrl={LONG_URL}
                shortUrl={SHORT_URL}
                expiresOn="2 November 2026 at 16:23"
                copied
                copyFailed={false}
                onCopy={noop}
                onShortenAnother={noop}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="copy refused by the browser">
            <ShortenCard title={strings.result.cardTitle}>
              <ShortUrlResult
                longUrl={LONG_URL}
                shortUrl={SHORT_URL}
                expiresOn="2 November 2026 at 16:23"
                copied={false}
                copyFailed
                onCopy={noop}
                onShortenAnother={noop}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="Account link, never expires">
            <ShortenCard title={strings.result.cardTitle}>
              <ShortUrlResult
                longUrl={LONG_URL}
                shortUrl={SHORT_URL}
                expiresOn={null}
                copied={false}
                copyFailed={false}
                onCopy={noop}
                onShortenAnother={noop}
              />
            </ShortenCard>
          </Specimen>
          <Specimen caption="very long Long URL (the field scrolls, the layout holds)">
            <ShortenCard title={strings.result.cardTitle}>
              <ShortUrlResult
                longUrl="https://docs.example.com/bundle?cluster=true&exclude_metadata_filter.field=display-type&exclude_metadata_filter.value=hidden&page=3&session=0123456789abcdef"
                shortUrl={SHORT_URL}
                expiresOn="2 November 2026 at 16:23"
                copied={false}
                copyFailed={false}
                onCopy={noop}
                onShortenAnother={noop}
              />
            </ShortenCard>
          </Specimen>
        </div>
      </Section>
    </main>
  )
}
