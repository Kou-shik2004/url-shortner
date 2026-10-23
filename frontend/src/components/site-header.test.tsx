import { screen, waitFor } from "@testing-library/react"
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
import { SiteHeader } from "./site-header"

let fetchMock: Mock<typeof fetch>

beforeEach(() => {
  localStorage.clear()
  fetchMock = vi.fn<typeof fetch>()
  client.setConfig({ baseUrl: "http://localhost", fetch: fetchMock })
  setAccessToken("tok-123")
  localStorage.setItem("shorty.session", "1")
})
afterEach(() => {
  client.setConfig({ baseUrl: "", fetch: undefined })
  setAccessToken(undefined)
})

describe("SiteHeader: signed out", () => {
  it("shows the name, Features, a Log in link and a Sign up link, and no account links", async () => {
    await renderInApp(<SiteHeader />, null)

    expect(await screen.findByRole("link", { name: "Shorty" })).toHaveAttribute(
      "href",
      "/"
    )
    expect(screen.getByRole("link", { name: "Features" })).toHaveAttribute(
      "href",
      "/#features"
    )
    expect(screen.getByRole("link", { name: "Log in" })).toHaveAttribute(
      "href",
      "/login"
    )
    expect(screen.getByRole("link", { name: "Sign up" })).toHaveAttribute(
      "href",
      "/signup"
    )
    expect(
      screen.queryByRole("link", { name: "Dashboard" })
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole("button", { name: "Log out" })
    ).not.toBeInTheDocument()
  })

  it("while it is not known yet who is signed in, shows neither pair (no flicker)", async () => {
    // The refresh that finds out who is signed in has not answered.
    fetchMock.mockReturnValue(new Promise(() => {}))
    await renderInApp(<SiteHeader />, "unknown")

    expect(
      await screen.findByRole("link", { name: "Shorty" })
    ).toBeInTheDocument()
    expect(
      screen.queryByRole("link", { name: "Log in" })
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole("link", { name: "Dashboard" })
    ).not.toBeInTheDocument()
  })
})

describe("SiteHeader: signed in", () => {
  it("shows Dashboard, the email and Log out instead of Log in and Sign up", async () => {
    await renderInApp(<SiteHeader />, { email: "creator@example.com" })

    expect(
      await screen.findByRole("link", { name: "Dashboard" })
    ).toHaveAttribute("href", "/dashboard")
    expect(screen.getByText("creator@example.com")).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Log out" })).toBeInTheDocument()
    expect(
      screen.queryByRole("link", { name: "Log in" })
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole("link", { name: "Sign up" })
    ).not.toBeInTheDocument()
  })

  it("Log out: tells the server, forgets the token and the hint, and shows Log in again", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))
    const { user, queryClient } = await renderInApp(<SiteHeader />, {
      email: "creator@example.com",
    })

    await user.click(await screen.findByRole("button", { name: "Log out" }))

    expect(
      await screen.findByRole("link", { name: "Log in" })
    ).toBeInTheDocument()
    const request = fetchMock.mock.calls[0][0] as Request
    expect(request.method).toBe("POST")
    expect(new URL(request.url).pathname).toBe("/api/v1/auth/logout")
    expect(queryClient.getQueryData(sessionQueryOptions.queryKey)).toBeNull()
    expect(localStorage.getItem("shorty.session")).toBeNull()
    const { getAccessToken } = await import("@/auth/token")
    expect(getAccessToken()).toBeUndefined()
  })

  it("Log out removes what was loaded for the Account (its links must not stay in memory)", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))
    const { user, queryClient } = await renderInApp(<SiteHeader />, {
      email: "creator@example.com",
    })
    queryClient.setQueryData(
      [{ _id: "listLinksApiV1UrlsGet" }],
      [{ short_code: "jlcYVYa" }]
    )

    await user.click(await screen.findByRole("button", { name: "Log out" }))

    await waitFor(() =>
      expect(
        queryClient.getQueryData([{ _id: "listLinksApiV1UrlsGet" }])
      ).toBeUndefined()
    )
  })

  it("if the server cannot be reached the Creator stays signed in and is told", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"))
    const { user, queryClient } = await renderInApp(<SiteHeader />, {
      email: "creator@example.com",
    })

    await user.click(await screen.findByRole("button", { name: "Log out" }))

    expect(
      await screen.findByText("Could not log out. Try again.")
    ).toBeInTheDocument()
    expect(queryClient.getQueryData(sessionQueryOptions.queryKey)).toEqual({
      email: "creator@example.com",
    })
    expect(screen.getByRole("button", { name: "Log out" })).toBeEnabled()
  })
})
