import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen, waitFor, within } from "@testing-library/react"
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
import { setAccessToken } from "@/auth/token"
import { client } from "@/client/client.gen"
import { LinksList } from "./links-list"

// A stand-in `fetch` plays the API; answer shapes are real ones of GET /api/v1/urls (checked
// against the running backend on 2026-10-24). The real API is covered by e2e/.
const json = (body: unknown, init: ResponseInit = {}) =>
  new Response(JSON.stringify(body), {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  })

const NEWER = {
  short_code: "jlcYVYa",
  short_url: "http://localhost:8000/api/v1/urls/jlcYVYa",
  destination_url: "https://en.wikipedia.org/wiki/Hedy_Lamarr",
  created_at: "2026-10-23T16:23:24.236279Z",
  click_count: 1200,
}
const OLDER = {
  short_code: "Ab3dE9f",
  short_url: "http://localhost:8000/api/v1/urls/Ab3dE9f",
  destination_url: "https://example.com/a/very/long/path?with=query",
  created_at: "2026-01-01T00:05:00Z",
  click_count: 0,
}

let fetchMock: Mock<typeof fetch>
const path = (call: unknown[]) => {
  const request = call[0] as Request
  return `${request.method} ${new URL(request.url).pathname}`
}
const callsTo = (key: string) =>
  fetchMock.mock.calls.filter((call) => path(call) === key)

beforeEach(() => {
  fetchMock = vi.fn<typeof fetch>()
  client.setConfig({ baseUrl: "http://localhost", fetch: fetchMock })
  setAccessToken("tok-123")
})
afterEach(() => {
  client.setConfig({ baseUrl: "", fetch: undefined })
  setAccessToken(undefined)
})

function renderList() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  render(
    <QueryClientProvider client={queryClient}>
      <LinksList />
    </QueryClientProvider>
  )
  return Object.assign(userEvent.setup(), { queryClient })
}
const rowOf = (code: string) =>
  screen.getByRole("row", { name: new RegExp(code) })

describe("LinksList: what is shown", () => {
  it("while loading: a busy status, no table yet", async () => {
    fetchMock.mockReturnValue(new Promise(() => {}))
    renderList()

    expect(
      await screen.findByRole("status", { name: "Loading your short URLs" })
    ).toBeInTheDocument()
    expect(screen.queryByRole("table")).not.toBeInTheDocument()
  })

  it("no links yet: invites the Creator to make one", async () => {
    fetchMock.mockResolvedValue(json([]))
    renderList()

    expect(await screen.findByText("No short URLs yet")).toBeInTheDocument()
    expect(
      screen.getByText("Shorten a URL above and it will show up here.")
    ).toBeInTheDocument()
    expect(screen.queryByRole("table")).not.toBeInTheDocument()
  })

  it("asks for the list with the Bearer token", async () => {
    fetchMock.mockResolvedValue(json([]))
    renderList()
    await screen.findByText("No short URLs yet")

    const request = callsTo("GET /api/v1/urls")[0][0] as Request
    expect(request.headers.get("Authorization")).toBe("Bearer tok-123")
  })

  it("each link: Short URL (a link), Long URL, day created, click count; in the order the API sent", async () => {
    fetchMock.mockResolvedValue(json([NEWER, OLDER]))
    renderList()

    await screen.findByRole("table")
    expect(
      screen.getAllByRole("columnheader").map((header) => header.textContent)
    ).toEqual(["Short URL", "Long URL", "Created", "Clicks", "Actions"])
    const [, first, second] = screen.getAllByRole("row")
    expect(
      within(first).getByRole("link", { name: NEWER.short_url })
    ).toHaveAttribute("href", NEWER.short_url)
    expect(within(first).getByText(NEWER.destination_url)).toBeInTheDocument()
    expect(within(first).getByText("23 October 2026")).toBeInTheDocument()
    expect(within(first).getByText("1,200")).toBeInTheDocument()
    expect(within(second).getByText("1 January 2026")).toBeInTheDocument()
    expect(within(second).getByText("0")).toBeInTheDocument()
  })

  it("a link opens in a new tab without giving the new page this one", async () => {
    fetchMock.mockResolvedValue(json([NEWER]))
    renderList()

    const link = await screen.findByRole("link", { name: NEWER.short_url })
    expect(link).toHaveAttribute("target", "_blank")
    expect(link).toHaveAttribute("rel", "noopener noreferrer")
  })
})

describe("LinksList: when loading fails", () => {
  it("says so, and Try again loads the list", async () => {
    fetchMock.mockResolvedValueOnce(json({ detail: "boom" }, { status: 500 }))
    fetchMock.mockResolvedValue(json([NEWER]))
    const user = renderList()

    expect(
      await screen.findByText("Could not load your short URLs")
    ).toBeInTheDocument()
    await user.click(screen.getByRole("button", { name: "Try again" }))

    expect(await screen.findByRole("table")).toBeInTheDocument()
    expect(
      screen.queryByText("Could not load your short URLs")
    ).not.toBeInTheDocument()
  })
})

describe("LinksList: delete", () => {
  it("asks first; Cancel changes nothing and sends nothing", async () => {
    fetchMock.mockResolvedValue(json([NEWER, OLDER]))
    const user = renderList()
    await screen.findByRole("table")

    await user.click(
      within(rowOf("jlcYVYa")).getByRole("button", { name: /Delete/ })
    )

    expect(
      await screen.findByText("Delete this short URL?")
    ).toBeInTheDocument()
    expect(
      screen.getByText("jlcYVYa will stop working. This cannot be undone.")
    ).toBeInTheDocument()
    await user.click(screen.getByRole("button", { name: "Cancel" }))
    await waitFor(() =>
      expect(
        screen.queryByText("Delete this short URL?")
      ).not.toBeInTheDocument()
    )
    expect(callsTo("DELETE /api/v1/urls/jlcYVYa")).toHaveLength(0)
    expect(rowOf("jlcYVYa")).toBeInTheDocument()
  })

  it("Delete sends DELETE for that link only and the row disappears at once", async () => {
    fetchMock.mockImplementation(async (input) =>
      (input as Request).method === "DELETE"
        ? new Response(null, {
            status: 202,
            headers: { "content-length": "0" },
          })
        : json([NEWER, OLDER])
    )
    const user = renderList()
    await screen.findByRole("table")

    await user.click(
      within(rowOf("jlcYVYa")).getByRole("button", { name: /Delete/ })
    )
    await user.click(await screen.findByRole("button", { name: "Delete" }))

    await waitFor(() =>
      expect(
        screen.queryByRole("row", { name: /jlcYVYa/ })
      ).not.toBeInTheDocument()
    )
    expect(callsTo("DELETE /api/v1/urls/jlcYVYa")).toHaveLength(1)
    expect(callsTo("DELETE /api/v1/urls/Ab3dE9f")).toHaveLength(0)
    expect(rowOf("Ab3dE9f")).toBeInTheDocument()
    expect(
      (callsTo("DELETE /api/v1/urls/jlcYVYa")[0][0] as Request).headers.get(
        "Authorization"
      )
    ).toBe("Bearer tok-123")
  })

  it("a refetch that still lists the link (the server deletes in the background) does not bring the row back", async () => {
    fetchMock.mockImplementation(async (input) =>
      (input as Request).method === "DELETE"
        ? new Response(null, {
            status: 202,
            headers: { "content-length": "0" },
          })
        : json([NEWER, OLDER])
    )
    const user = renderList()
    await screen.findByRole("table")
    await user.click(
      within(rowOf("jlcYVYa")).getByRole("button", { name: /Delete/ })
    )
    await user.click(await screen.findByRole("button", { name: "Delete" }))
    await waitFor(() =>
      expect(
        screen.queryByRole("row", { name: /jlcYVYa/ })
      ).not.toBeInTheDocument()
    )

    await user.queryClient.invalidateQueries()

    await waitFor(() =>
      expect(callsTo("GET /api/v1/urls").length).toBeGreaterThan(1)
    )
    expect(
      screen.queryByRole("row", { name: /jlcYVYa/ })
    ).not.toBeInTheDocument()
    expect(rowOf("Ab3dE9f")).toBeInTheDocument()
  })

  it("deletes the link of the row that was clicked, also when it is not the first", async () => {
    fetchMock.mockImplementation(async (input) =>
      (input as Request).method === "DELETE"
        ? new Response(null, {
            status: 202,
            headers: { "content-length": "0" },
          })
        : json([NEWER, OLDER])
    )
    const user = renderList()
    await screen.findByRole("table")

    await user.click(
      within(rowOf("Ab3dE9f")).getByRole("button", { name: /Delete/ })
    )
    expect(
      await screen.findByText(
        "Ab3dE9f will stop working. This cannot be undone."
      )
    ).toBeInTheDocument()
    await user.click(screen.getByRole("button", { name: "Delete" }))

    await waitFor(() =>
      expect(
        screen.queryByRole("row", { name: /Ab3dE9f/ })
      ).not.toBeInTheDocument()
    )
    expect(callsTo("DELETE /api/v1/urls/Ab3dE9f")).toHaveLength(1)
    expect(callsTo("DELETE /api/v1/urls/jlcYVYa")).toHaveLength(0)
    expect(rowOf("jlcYVYa")).toBeInTheDocument()
  })

  it("deleting the last link shows the empty state", async () => {
    fetchMock.mockImplementation(async (input) =>
      (input as Request).method === "DELETE"
        ? new Response(null, {
            status: 202,
            headers: { "content-length": "0" },
          })
        : json([NEWER])
    )
    const user = renderList()
    await screen.findByRole("table")

    await user.click(
      within(rowOf("jlcYVYa")).getByRole("button", { name: /Delete/ })
    )
    await user.click(await screen.findByRole("button", { name: "Delete" }))

    expect(await screen.findByText("No short URLs yet")).toBeInTheDocument()
  })

  it("when the server refuses: the row stays and a message says so", async () => {
    fetchMock.mockImplementation(async (input) =>
      (input as Request).method === "DELETE"
        ? json({ detail: "boom" }, { status: 500 })
        : json([NEWER])
    )
    const user = renderList()
    await screen.findByRole("table")

    await user.click(
      within(rowOf("jlcYVYa")).getByRole("button", { name: /Delete/ })
    )
    await user.click(await screen.findByRole("button", { name: "Delete" }))

    expect(
      await screen.findByText("Could not delete the short URL. Try again.")
    ).toBeInTheDocument()
    expect(rowOf("jlcYVYa")).toBeInTheDocument()
  })
})

describe("LinksList: copy refused by the browser", () => {
  it("says so on that row and does not show Copied", async () => {
    fetchMock.mockResolvedValue(json([NEWER]))
    const user = renderList()
    await screen.findByRole("table")
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: vi
          .fn()
          .mockRejectedValue(new DOMException("Denied", "NotAllowedError")),
      },
      configurable: true,
    })

    await user.click(
      within(rowOf("jlcYVYa")).getByRole("button", { name: /Copy/ })
    )

    expect(
      await within(rowOf("jlcYVYa")).findByRole("button", {
        name: /Could not copy/,
      })
    ).toBeInTheDocument()
    expect(
      within(rowOf("jlcYVYa")).queryByRole("button", { name: /Copied/ })
    ).not.toBeInTheDocument()
  })
})

describe("LinksList: copy", () => {
  it("copies that row's Short URL and only that row says Copied", async () => {
    fetchMock.mockResolvedValue(json([NEWER, OLDER]))
    const user = renderList()
    await screen.findByRole("table")

    await user.click(
      within(rowOf("Ab3dE9f")).getByRole("button", { name: /Copy/ })
    )

    // userEvent.setup() installs a clipboard in jsdom; read back what the page wrote.
    expect(await navigator.clipboard.readText()).toBe(OLDER.short_url)
    expect(
      within(rowOf("Ab3dE9f")).getByRole("button", { name: /Copied/ })
    ).toBeInTheDocument()
    expect(
      within(rowOf("jlcYVYa")).queryByRole("button", { name: /Copied/ })
    ).not.toBeInTheDocument()
  })
})
