import { waitFor } from "@testing-library/react"
import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
  type Mock,
} from "vitest"

import "@/api"
import { setAccessToken } from "@/auth/token"
import { sessionQueryOptions } from "@/auth/use-session"
import { client } from "@/client/client.gen"
import { renderInApp } from "@/test-utils"
import { DashboardPage } from "./dashboard-page"

let fetchMock: Mock<typeof fetch>

beforeEach(() => {
  fetchMock = vi.fn<typeof fetch>()
  fetchMock.mockImplementation(
    async () =>
      new Response("[]", { headers: { "Content-Type": "application/json" } })
  )
  client.setConfig({ baseUrl: "http://localhost", fetch: fetchMock })
  setAccessToken("tok-123")
})
afterEach(() => {
  client.setConfig({ baseUrl: "", fetch: undefined })
  setAccessToken(undefined)
})

describe("DashboardPage", () => {
  it("stays while someone is signed in", async () => {
    const { router } = await renderInApp(<DashboardPage />, {
      email: "creator@example.com",
    })

    expect(router.state.location.pathname).toBe("/")
  })

  it("sends the visitor to Log in when the session is lost while the page is open", async () => {
    const { router, queryClient } = await renderInApp(<DashboardPage />, {
      email: "creator@example.com",
    })

    queryClient.setQueryData(sessionQueryOptions.queryKey, null)

    await waitFor(() => expect(router.state.location.pathname).toBe("/login"))
  })
})
