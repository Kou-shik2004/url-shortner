// Every piece of text the Creator reads. Wording rules: DESIGN.md ("URL", "Long URL", "Short URL").

const plural = (count: number, word: string) =>
  `${count} ${word}${count === 1 ? "" : "s"}`

export const strings = {
  appName: "URL Shortener",
  hero: {
    title: "Paste a long URL, get a short one.",
    body: "No account needed. Short URLs made without an account expire after 10 days.",
  },
  form: {
    cardTitle: "Shorten a URL",
    longUrlLabel: "Long URL",
    placeholder: "https://example.com/a/very/long/path",
    submit: "Shorten URL",
    submitting: "Shortening…",
  },
  result: {
    cardTitle: "Your short URL",
    longUrlLabel: "Long URL",
    shortUrlLabel: "Short URL",
    copy: "Copy",
    copied: "Copied",
    copyIconLabel: "Copy short URL",
    copyFailed: "Could not copy. Select the Short URL and copy it by hand.",
    copiedAnnouncement: "Short URL copied to the clipboard",
    visit: "Visit URL",
    another: "Shorten another URL",
    expires: (date: string) => `Expires ${date}.`,
    neverExpires: "This short URL does not expire.",
  },
  // Field-level errors (API answer 422, or an empty field).
  fieldErrors: {
    empty: "Paste a URL to shorten.",
    notAUrl:
      "That is not a URL. Paste one that starts with http:// or https://.",
    scheme: "Only http:// and https:// URLs can be shortened.",
    tooLong: "That URL is too long. The limit is 2048 characters.",
    ownDomain: "That URL already points to this site. Paste a different one.",
  },
  // Form-level problems shown in an Alert.
  alerts: {
    rateLimited: {
      title: "Too many requests",
      message: (seconds: number | null) =>
        seconds === null
          ? "You have shortened too many URLs. Wait a minute and try again."
          : `You have shortened too many URLs. Try again in ${plural(seconds, "second")}.`,
    },
    network: {
      title: "Cannot reach the server",
      message: "Check your connection and try again.",
    },
    generic: {
      title: "Something went wrong",
      message: "The server could not shorten this URL. Try again in a moment.",
    },
  },
} as const
