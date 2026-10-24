const DATE = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
})
// h23 so midnight reads 00:05, not 24:05.
const TIME = new Intl.DateTimeFormat("en-GB", {
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
})

// The day something was created, in the Creator's own time zone: "23 October 2026".
export function formatDay(iso: string): string {
  return DATE.format(new Date(iso))
}

// The Expiry is an exact moment, so the time is shown too: a link that "expires 2 November" is
// not still working all day. Shown in the Creator's own time zone. Null: it never expires.
export function formatExpiry(expiresAt: string | null): string | null {
  if (expiresAt === null) return null
  const moment = new Date(expiresAt)
  return `${DATE.format(moment)} at ${TIME.format(moment)}`
}

// A Short URL as it is read in a table: the scheme adds length and no meaning. Only the start is cut.
export function withoutScheme(url: string): string {
  return url.replace(/^https?:\/\//, "")
}
