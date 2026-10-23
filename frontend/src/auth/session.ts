import { meApiV1AuthMeGet, refreshApiV1AuthRefreshPost } from "@/client"
import { setAccessToken } from "./token"

export type Session = { email: string }

// The refresh cookie is httpOnly, so the page cannot see whether one exists. This flag (not a
// token, it grants nothing) remembers that this browser signed in. Most visitors never do; for
// them the app skips the refresh request, which would fail with a 401 on every page load.
const SIGNED_IN_HINT = "shorty.session"

function hasHint(): boolean {
  try {
    return localStorage.getItem(SIGNED_IN_HINT) === "1"
  } catch {
    // Storage is blocked: we cannot know, so the server is asked.
    return true
  }
}

function setHint(signedIn: boolean) {
  try {
    if (signedIn) localStorage.setItem(SIGNED_IN_HINT, "1")
    else localStorage.removeItem(SIGNED_IN_HINT)
  } catch {
    // Blocked storage: nothing to remember with; hasHint() then always asks the server.
  }
}

// After login or sign-up: the access token goes in memory, the hint in storage.
export function startSession(accessToken: string) {
  setAccessToken(accessToken)
  setHint(true)
}

export function endSession() {
  setAccessToken(undefined)
  setHint(false)
}

// The app (src/main.tsx) wants to know when a refresh is refused: nobody is signed in any more,
// whatever the page still shows.
let sessionLost: (() => void) | undefined
export function onSessionLost(listener: (() => void) | undefined) {
  sessionLost = listener
}
export function notifySessionLost() {
  sessionLost?.()
}

let refreshing: Promise<boolean> | undefined

// Trades the refresh cookie for a new access token. The server rotates the cookie on every call
// and rejects one that was already used, so two calls at once would fail: everyone who asks while
// a refresh is running shares it. Any failure (no cookie, 401, 429, 503 when the general Redis is
// down, no network) means signed out.
export function refreshSession(): Promise<boolean> {
  refreshing ??= (async () => {
    const { data } = await refreshApiV1AuthRefreshPost()
    if (data === undefined) {
      endSession()
      notifySessionLost()
      return false
    }
    startSession(data.access_token)
    return true
  })().finally(() => {
    refreshing = undefined
  })
  return refreshing
}

// What the app asks when a page opens: is there a signed-in Account? (null: signed out)
export async function loadSession(): Promise<Session | null> {
  if (!hasHint()) return null
  if (!(await refreshSession())) return null
  // The refresh worked, so a failure here (429, 503, no network) is a hiccup, not a reason to
  // break the page: treat it as signed out; the next page load asks again.
  const { data } = await meApiV1AuthMeGet()
  return data ? { email: data.email } : null
}
