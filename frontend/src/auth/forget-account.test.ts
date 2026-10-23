import { QueryClient } from "@tanstack/react-query"
import { describe, expect, it } from "vitest"

import { forgetAccount, forgetAccountWhenSessionIsLost } from "./forget-account"
import type { Session } from "./session"
import { notifySessionLost } from "./session"
import { sessionQueryOptions } from "./use-session"

const LINKS_KEY = [{ _id: "listLinksApiV1UrlsGet" }]

function clientWithAnAccount() {
  const queryClient = new QueryClient()
  const session: Session = { email: "creator@example.com" }
  queryClient.setQueryData(sessionQueryOptions.queryKey, session)
  queryClient.setQueryData(LINKS_KEY, [{ short_code: "jlcYVYa" }])
  return queryClient
}

describe("forgetAccount", () => {
  it("makes the session signed out and drops everything that was loaded for the Account", () => {
    const queryClient = clientWithAnAccount()

    forgetAccount(queryClient)

    expect(queryClient.getQueryData(sessionQueryOptions.queryKey)).toBeNull()
    expect(queryClient.getQueryData(LINKS_KEY)).toBeUndefined()
  })
})

describe("forgetAccountWhenSessionIsLost", () => {
  it("does the same when the app learns that the session is lost", () => {
    const queryClient = clientWithAnAccount()
    forgetAccountWhenSessionIsLost(queryClient)

    notifySessionLost()

    expect(queryClient.getQueryData(sessionQueryOptions.queryKey)).toBeNull()
    expect(queryClient.getQueryData(LINKS_KEY)).toBeUndefined()
  })
})
