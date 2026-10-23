// Every piece of text the Creator reads. Wording rules: DESIGN.md ("URL", "Long URL", "Short URL").

const plural = (count: number, word: string) =>
  `${count} ${word}${count === 1 ? "" : "s"}`

export const strings = {
  appName: "Shorty",
  hero: {
    title: "Paste a long URL, get a short one.",
    body: "No account needed. Short URLs made without an account expire after 10 days.",
    bodySignedIn: "You are signed in, so the short URLs you make never expire.",
  },
  header: {
    features: "Features",
    dashboard: "Dashboard",
    login: "Log in",
    signup: "Sign up",
    logout: "Log out",
    logoutFailed: "Could not log out. Try again.",
  },
  dashboard: {
    title: "Dashboard",
    intro: "Short URLs you make while signed in never expire.",
    listTitle: "Your short URLs",
    loading: "Loading your short URLs",
    empty: {
      title: "No short URLs yet",
      body: "Shorten a URL above and it will show up here.",
    },
    loadFailed: {
      title: "Could not load your short URLs",
      body: "Check your connection and try again.",
      retry: "Try again",
    },
    columns: {
      short: "Short URL",
      long: "Long URL",
      created: "Created",
      clicks: "Clicks",
      actions: "Actions",
    },
    copy: "Copy",
    copied: "Copied",
    copyFailed: "Could not copy",
    copiedAnnouncement: "Short URL copied to the clipboard",
    delete: "Delete",
    deleteConfirm: {
      title: "Delete this short URL?",
      body: (code: string) =>
        `${code} will stop working. This cannot be undone.`,
      cancel: "Cancel",
      confirm: "Delete",
    },
    deleteFailed: "Could not delete the short URL. Try again.",
  },
  auth: {
    emailLabel: "Email",
    emailPlaceholder: "you@example.com",
    passwordLabel: "Password",
    passwordHint: "8 to 128 characters.",
    login: {
      title: "Log in",
      submit: "Log in",
      submitting: "Logging in…",
      switchPrompt: "No account yet?",
      switchLink: "Sign up",
    },
    signup: {
      title: "Sign up",
      submit: "Create account",
      submitting: "Creating account…",
      switchPrompt: "Already have an account?",
      switchLink: "Log in",
    },
    fieldErrors: {
      emailEmpty: "Enter your email.",
      emailInvalid: "Enter a valid email address.",
      emailTaken: "An account with this email already exists. Log in instead.",
      passwordEmpty: "Enter your password.",
      passwordRule: "Use a password of 8 to 128 characters.",
    },
    alerts: {
      loginFailed: {
        title: "Could not log in",
        message:
          "The email or the password is wrong. Check them and try again.",
      },
      rateLimited: {
        title: "Too many attempts",
        message: (seconds: number | null) =>
          seconds === null
            ? "Wait a minute and try again."
            : `Try again in ${plural(seconds, "second")}.`,
      },
      generic: {
        title: "Something went wrong",
        message: "The server could not do this. Try again in a moment.",
      },
    },
  },
  features: {
    title: "What you get with Shorty",
    example: "Example",
    shortUrl: {
      title: "A short URL for any long one",
      body: "Every short URL is a 7-character code. Paste a URL of up to 2048 characters and get one back.",
      longCaption: "Long URL",
      shortCaption: "Short URL",
      sampleLong: "https://en.wikipedia.org/wiki/Hedy_Lamarr",
      sampleCode: "jlcYVYa",
    },
    anonymous: {
      title: "No account needed",
      body: "A short URL you make without signing in works for 10 days.",
      timelineLabel:
        "A short URL made without an account works on days 1 to 10 and then expires.",
      first: "Day 1",
      last: "Expires",
    },
    account: {
      title: "Keep short URLs as long as you like",
      body: "With an account your short URLs never expire. See all of them in one list and delete the ones you no longer want.",
      badge: "Never expires",
    },
    clicks: {
      title: "Know how often a short URL is opened",
      body: "Every short URL counts its clicks. With an account you see the total for each one.",
      unit: "clicks",
      sampleCode: "jlcYVYa",
      sampleCount: "128",
    },
    fast: {
      title: "Opens straight away",
      body: "Opening a short URL sends the visitor on to the long URL right away.",
      visit: "Someone opens the short URL",
      redirect: "Sent on to the long URL",
    },
  },
  account: {
    title: "Keep your short URLs. Make an account.",
    body: "Your short URLs never expire, and you can see how often each one is opened.",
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
