import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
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
import { client } from "@/client/client.gen"
import { ShortenPage } from "./shorten-page"

// The test gives the HTTP client a stand-in `fetch`, only to see what the page sends and to
// replay answers. The real backend is covered by the Playwright tests (e2e/).
// Response bodies below are real answers of POST /api/v1/urls, checked on 2026-10-24.
const CREATED = {
  short_code: "jlcYVYa",
  short_url: "http://localhost:8000/api/v1/urls/jlcYVYa",
  destination_url: "https://en.wikipedia.org/wiki/Hedy_Lamarr",
  created_at: "2026-10-23T16:23:24.236279Z",
  expires_at: "2026-11-02T16:23:24.236279Z",
}

const json = (body: unknown, init: ResponseInit) =>
  new Response(JSON.stringify(body), {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  })

let fetchMock: Mock<typeof fetch>

beforeEach(() => {
  fetchMock = vi.fn<typeof fetch>()
  // jsdom needs an absolute URL; the app itself uses a relative one.
  client.setConfig({ baseUrl: "http://localhost", fetch: fetchMock })
})

afterEach(() => {
  client.setConfig({ baseUrl: "", fetch: undefined })
})

function renderPage() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <ShortenPage />
    </QueryClientProvider>
  )
  return userEvent.setup()
}

const submitButton = () => screen.getByRole("button", { name: "Shorten URL" })
const field = () => screen.getByLabelText("Long URL")

describe("ShortenPage: before sending", () => {
  it.each([
    ["nothing", ""],
    ["only spaces", "   "],
  ])("%s typed: shows an error and sends no request", async (_name, text) => {
    const user = renderPage()
    if (text) await user.type(field(), text)

    await user.click(submitButton())

    expect(screen.getByText("Paste a URL to shorten.")).toBeInTheDocument()
    expect(field()).toHaveAttribute("aria-invalid", "true")
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it("typing again clears the empty error", async () => {
    const user = renderPage()
    await user.click(submitButton())

    await user.type(field(), "h")

    expect(
      screen.queryByText("Paste a URL to shorten.")
    ).not.toBeInTheDocument()
    expect(field()).not.toHaveAttribute("aria-invalid")
  })

  it("puts the cursor in the field when the page opens", () => {
    renderPage()

    expect(field()).toHaveFocus()
  })
})

describe("ShortenPage: sending", () => {
  it("sends one POST to /api/v1/urls with the URL trimmed of spaces", async () => {
    fetchMock.mockReturnValue(new Promise(() => {}))
    const user = renderPage()

    await user.type(field(), "  https://example.com/a  ")
    await user.click(submitButton())

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const request = fetchMock.mock.calls[0][0] as Request
    expect(request.method).toBe("POST")
    expect(new URL(request.url).pathname).toBe("/api/v1/urls")
    expect(await request.json()).toEqual({ url: "https://example.com/a" })
  })

  it("while waiting: the button says Shortening… and is disabled, so Enter cannot send twice", async () => {
    fetchMock.mockReturnValue(new Promise(() => {}))
    const user = renderPage()
    await user.type(field(), "https://example.com/a")

    await user.click(submitButton())

    const waiting = await screen.findByRole("button", { name: "Shortening…" })
    expect(waiting).toBeDisabled()
    await user.type(field(), "{Enter}")
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})

describe("ShortenPage: answers", () => {
  it("201: shows the Short URL, the Expiry, a Visit link, and no form", async () => {
    fetchMock.mockResolvedValue(json(CREATED, { status: 201 }))
    const user = renderPage()
    await user.type(field(), "https://en.wikipedia.org/wiki/Hedy_Lamarr")

    await user.click(submitButton())

    expect(await screen.findByLabelText("Short URL")).toHaveValue(
      "http://localhost:8000/api/v1/urls/jlcYVYa"
    )
    expect(screen.getByLabelText("Long URL")).toHaveValue(
      "https://en.wikipedia.org/wiki/Hedy_Lamarr"
    )
    expect(
      screen.getByText("Expires 2 November 2026 at 16:23.")
    ).toBeInTheDocument()
    const visit = screen.getByRole("link", { name: "Visit URL" })
    expect(visit).toHaveAttribute(
      "href",
      "http://localhost:8000/api/v1/urls/jlcYVYa"
    )
    expect(visit).toHaveAttribute("target", "_blank")
    expect(visit).toHaveAttribute("rel", "noopener noreferrer")
    expect(
      screen.queryByRole("button", { name: "Shorten URL" })
    ).not.toBeInTheDocument()
  })

  it("201: moves the cursor to the Short URL, so a keyboard user is not sent back to the top", async () => {
    fetchMock.mockResolvedValue(json(CREATED, { status: 201 }))
    const user = renderPage()
    await user.type(field(), "https://en.wikipedia.org/wiki/Hedy_Lamarr")

    await user.click(submitButton())

    expect(await screen.findByLabelText("Short URL")).toHaveFocus()
  })

  it("201 for an Account's link (expires_at null): says it does not expire", async () => {
    fetchMock.mockResolvedValue(
      json({ ...CREATED, expires_at: null }, { status: 201 })
    )
    const user = renderPage()
    await user.type(field(), "https://example.com/a")

    await user.click(submitButton())

    expect(
      await screen.findByText("This short URL does not expire.")
    ).toBeInTheDocument()
  })

  it("Copy writes the Short URL to the clipboard and the button says Copied", async () => {
    fetchMock.mockResolvedValue(json(CREATED, { status: 201 }))
    const user = renderPage()
    await user.type(field(), "https://en.wikipedia.org/wiki/Hedy_Lamarr")
    await user.click(submitButton())

    await user.click(await screen.findByRole("button", { name: "Copy" }))

    // userEvent.setup() installs its own clipboard in jsdom; read back what the page wrote.
    expect(await navigator.clipboard.readText()).toBe(
      "http://localhost:8000/api/v1/urls/jlcYVYa"
    )
    expect(
      await screen.findByRole("button", { name: "Copied" })
    ).toBeInTheDocument()
  })

  it("Copy refused by the browser: says so in words and does not show Copied", async () => {
    fetchMock.mockResolvedValue(json(CREATED, { status: 201 }))
    const user = renderPage()
    await user.type(field(), "https://en.wikipedia.org/wiki/Hedy_Lamarr")
    await user.click(submitButton())
    await screen.findByLabelText("Short URL")
    // After userEvent.setup(): its own clipboard is replaced by one that refuses.
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: vi
          .fn()
          .mockRejectedValue(new DOMException("Denied", "NotAllowedError")),
      },
      configurable: true,
    })

    await user.click(screen.getByRole("button", { name: "Copy" }))

    expect(
      await screen.findByText(
        "Could not copy. Select the Short URL and copy it by hand."
      )
    ).toBeInTheDocument()
    expect(
      screen.queryByRole("button", { name: "Copied" })
    ).not.toBeInTheDocument()
  })

  it("Shorten another URL: back to an empty form, with the cursor in it", async () => {
    fetchMock.mockResolvedValue(json(CREATED, { status: 201 }))
    const user = renderPage()
    await user.type(field(), "https://en.wikipedia.org/wiki/Hedy_Lamarr")
    await user.click(submitButton())

    await user.click(
      await screen.findByRole("button", { name: "Shorten another URL" })
    )

    await waitFor(() => expect(field()).toHaveValue(""))
    expect(field()).toHaveFocus()
    expect(screen.queryByLabelText("Short URL")).not.toBeInTheDocument()
  })

  it("422: the message appears under the field and the typed URL stays", async () => {
    fetchMock.mockResolvedValue(
      json(
        {
          detail: [
            {
              type: "url_parsing",
              loc: ["body", "url"],
              msg: "Input should be a valid URL, relative URL without a base",
            },
          ],
        },
        { status: 422 }
      )
    )
    const user = renderPage()
    await user.type(field(), "not a url")

    await user.click(submitButton())

    expect(
      await screen.findByText(
        "That is not a URL. Paste one that starts with http:// or https://."
      )
    ).toBeInTheDocument()
    expect(field()).toHaveValue("not a url")
    expect(field()).toHaveAttribute("aria-invalid", "true")
    expect(submitButton()).toBeEnabled()
  })

  it("422: the message is linked to the field, so a screen reader hears the reason", async () => {
    fetchMock.mockResolvedValue(
      json(
        {
          detail: [
            {
              type: "url_scheme",
              loc: ["body", "url"],
              msg: "URL scheme should be 'http' or 'https'",
            },
          ],
        },
        { status: 422 }
      )
    )
    const user = renderPage()
    await user.type(field(), "javascript:alert(1)")

    await user.click(submitButton())

    const message = await screen.findByText(
      "Only http:// and https:// URLs can be shortened."
    )
    expect(field()).toHaveAttribute("aria-describedby", message.id)
    expect(message.id).not.toBe("")
  })

  it("an empty submit links its message to the field too", async () => {
    const user = renderPage()

    await user.click(submitButton())

    const message = screen.getByText("Paste a URL to shorten.")
    expect(field()).toHaveAttribute("aria-describedby", message.id)
    expect(message.id).not.toBe("")
  })

  it("429: an alert says when to try again, the form stays usable", async () => {
    fetchMock.mockResolvedValue(
      json(
        { detail: "Too many requests" },
        { status: 429, headers: { "Retry-After": "60" } }
      )
    )
    const user = renderPage()
    await user.type(field(), "https://example.com/a")

    await user.click(submitButton())

    expect(await screen.findByText("Too many requests")).toBeInTheDocument()
    expect(
      screen.getByText(
        "You have shortened too many URLs. Try again in 60 seconds."
      )
    ).toBeInTheDocument()
    expect(field()).toHaveValue("https://example.com/a")
    expect(submitButton()).toBeEnabled()
  })

  it("network failure: a connection alert", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"))
    const user = renderPage()
    await user.type(field(), "https://example.com/a")

    await user.click(submitButton())

    expect(
      await screen.findByText("Cannot reach the server")
    ).toBeInTheDocument()
    expect(
      screen.getByText("Check your connection and try again.")
    ).toBeInTheDocument()
  })

  it("an error disappears when the Creator edits the URL", async () => {
    fetchMock.mockResolvedValue(
      json({ detail: "Too many requests" }, { status: 429 })
    )
    const user = renderPage()
    await user.type(field(), "https://example.com/a")
    await user.click(submitButton())
    await screen.findByText("Too many requests")

    await user.type(field(), "b")

    expect(screen.queryByText("Too many requests")).not.toBeInTheDocument()
  })
})
