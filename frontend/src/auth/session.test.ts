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
import { createLinkApiV1UrlsPost, listLinksApiV1UrlsGet } from "@/client"
import { client } from "@/client/client.gen"
import { getAccessToken, setAccessToken } from "./token"
import {
  endSession,
  onSessionLost,
  loadSession,
  refreshSession,
  startSession,
} from "./session"

// A stand-in `fetch` plays the API; the real API is covered by the Playwright tests (e2e/).
// Answer shapes are real ones of /api/v1 (checked against the running backend on 2026-10-24).
const json = (body: unknown, init: ResponseInit = {}) =>
  new Response(JSON.stringify(body), {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  })
const unauthorized = () =>
  json({ detail: "Not authenticated" }, { status: 401 })

type Handler = (request: Request) => Response | Promise<Response>
let fetchMock: Mock<typeof fetch>

function serve(handlers: Record<string, Handler>) {
  fetchMock.mockImplementation(async (input) => {
    const request = input as Request
    const key = `${request.method} ${new URL(request.url).pathname}`
    const handler = handlers[key]
    if (!handler) throw new Error(`unexpected request: ${key}`)
    return handler(request)
  })
}
const calls = (key: string) =>
  fetchMock.mock.calls.filter(
    ([r]) =>
      `${(r as Request).method} ${new URL((r as Request).url).pathname}` === key
  )

beforeEach(() => {
  onSessionLost(undefined)
  localStorage.clear()
  fetchMock = vi.fn<typeof fetch>()
  client.setConfig({ baseUrl: "http://localhost", fetch: fetchMock })
  setAccessToken(undefined)
})
afterEach(() => {
  client.setConfig({ baseUrl: "", fetch: undefined })
  setAccessToken(undefined)
})

describe("a request that gets 401 while signed in", () => {
  it("refreshes once, retries with the new token and returns the answer", async () => {
    setAccessToken("old")
    serve({
      "GET /api/v1/urls": (request) =>
        request.headers.get("Authorization") === "Bearer new"
          ? json([])
          : unauthorized(),
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "new", token_type: "bearer" }),
    })

    const { data, error } = await listLinksApiV1UrlsGet()

    expect(error).toBeUndefined()
    expect(data).toEqual([])
    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(1)
    expect(calls("GET /api/v1/urls")).toHaveLength(2)
    expect(getAccessToken()).toBe("new")
  })

  it("sends the same body again when it retries a POST", async () => {
    setAccessToken("old")
    const bodies: string[] = []
    serve({
      "POST /api/v1/urls": async (request) => {
        bodies.push(await request.text())
        return request.headers.get("Authorization") === "Bearer new"
          ? json({ short_code: "jlcYVYa" }, { status: 201 })
          : unauthorized()
      },
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "new", token_type: "bearer" }),
    })

    const { response } = await createLinkApiV1UrlsPost({
      body: { url: "https://example.com/a" },
    })

    expect(response?.status).toBe(201)
    expect(bodies).toEqual([
      '{"url":"https://example.com/a"}',
      '{"url":"https://example.com/a"}',
    ])
  })

  it("gives up with the original 401 when the refresh is refused, and forgets the token", async () => {
    setAccessToken("old")
    serve({
      "GET /api/v1/urls": unauthorized,
      "POST /api/v1/auth/refresh": () =>
        json({ detail: "Invalid refresh token" }, { status: 401 }),
    })

    const { data, response } = await listLinksApiV1UrlsGet()

    expect(data).toBeUndefined()
    expect(response?.status).toBe(401)
    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(1)
    expect(calls("GET /api/v1/urls")).toHaveLength(1)
    expect(getAccessToken()).toBeUndefined()
  })

  it("does not loop: a retry that is refused again is returned as it is", async () => {
    setAccessToken("old")
    serve({
      "GET /api/v1/urls": unauthorized,
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "new", token_type: "bearer" }),
    })

    const { response } = await listLinksApiV1UrlsGet()

    expect(response?.status).toBe(401)
    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(1)
    expect(calls("GET /api/v1/urls")).toHaveLength(2)
  })

  it("two requests refused together cause one refresh", async () => {
    setAccessToken("old")
    serve({
      "GET /api/v1/urls": (request) =>
        request.headers.get("Authorization") === "Bearer new"
          ? json([])
          : unauthorized(),
      "POST /api/v1/auth/refresh": async () => {
        await new Promise((done) => setTimeout(done, 20))
        return json({ access_token: "new", token_type: "bearer" })
      },
    })

    const [first, second] = await Promise.all([
      listLinksApiV1UrlsGet(),
      listLinksApiV1UrlsGet(),
    ])

    expect(first.data).toEqual([])
    expect(second.data).toEqual([])
    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(1)
  })

  it("a late 401 for the old token reuses the token that was refreshed meanwhile", async () => {
    setAccessToken("old")
    let releaseSecond: () => void = () => {}
    const secondMayAnswer = new Promise<void>((done) => (releaseSecond = done))
    let listCalls = 0
    serve({
      "GET /api/v1/urls": async (request) => {
        if (request.headers.get("Authorization") === "Bearer new")
          return json([])
        listCalls += 1
        if (listCalls === 2) await secondMayAnswer
        return unauthorized()
      },
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "new", token_type: "bearer" }),
    })

    const first = listLinksApiV1UrlsGet()
    const second = listLinksApiV1UrlsGet()
    expect((await first).data).toEqual([])
    releaseSecond()

    expect((await second).data).toEqual([])
    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(1)
  })
})

describe("a request that gets 401 while signed out", () => {
  it("is returned as it is, with no refresh (nobody is signed in)", async () => {
    serve({ "GET /api/v1/urls": unauthorized })

    const { response } = await listLinksApiV1UrlsGet()

    expect(response?.status).toBe(401)
    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(0)
  })
})

describe("a request that was sent without a token", () => {
  it("is not retried even if someone signed in while it was on its way", async () => {
    // e.g. a wrong-password login (401) while another tab's login finished.
    serve({
      "GET /api/v1/urls": () => {
        setAccessToken("signed-in-meanwhile")
        return unauthorized()
      },
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "new", token_type: "bearer" }),
    })

    const { response, error } = await listLinksApiV1UrlsGet()

    expect(response?.status).toBe(401)
    // The server's own answer comes through (not an error thrown inside the interceptor).
    expect(error).toMatchObject({
      status: 401,
      body: { detail: "Not authenticated" },
    })
    expect(calls("GET /api/v1/urls")).toHaveLength(1)
    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(0)
  })
})

describe("refreshSession", () => {
  it("stores the access token in memory and reports success", async () => {
    serve({
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "abc", token_type: "bearer" }),
    })

    expect(await refreshSession()).toBe(true)
    expect(getAccessToken()).toBe("abc")
  })

  it.each([
    ["401 (no or used cookie)", 401],
    ["503 (the general Redis is down)", 503],
    ["429 (rate limited)", 429],
  ])("treats %s as signed out", async (_name, status) => {
    setAccessToken("stale")
    serve({
      "POST /api/v1/auth/refresh": () => json({ detail: "x" }, { status }),
    })

    expect(await refreshSession()).toBe(false)
    expect(getAccessToken()).toBeUndefined()
  })

  it("treats a network failure as signed out", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"))

    expect(await refreshSession()).toBe(false)
  })
})

describe("loadSession (what the app asks when a page opens)", () => {
  it("signed in: refreshes, then reads who the Account is", async () => {
    startSession("earlier")
    serve({
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "abc", token_type: "bearer" }),
      "GET /api/v1/auth/me": (request) =>
        request.headers.get("Authorization") === "Bearer abc"
          ? json({
              email: "creator@example.com",
              created_at: "2026-10-24T09:30:00Z",
            })
          : unauthorized(),
    })

    expect(await loadSession()).toEqual({ email: "creator@example.com" })
  })

  it("signed out: null, and /me is never asked", async () => {
    startSession("earlier")
    serve({
      "POST /api/v1/auth/refresh": () =>
        json({ detail: "Invalid refresh token" }, { status: 401 }),
    })

    expect(await loadSession()).toBeNull()
    expect(calls("GET /api/v1/auth/me")).toHaveLength(0)
  })

  it("a browser that never signed in does not ask the server at all (most visitors are anonymous)", async () => {
    expect(await loadSession()).toBeNull()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it("a refused refresh forgets the hint, so the next page load asks nothing", async () => {
    startSession("earlier")
    serve({
      "POST /api/v1/auth/refresh": () =>
        json({ detail: "Invalid refresh token" }, { status: 401 }),
    })
    expect(await loadSession()).toBeNull()

    fetchMock.mockClear()
    expect(await loadSession()).toBeNull()

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it("when the browser blocks storage, it asks the server (it cannot know)", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError")
    })
    serve({
      "POST /api/v1/auth/refresh": () =>
        json({ detail: "Invalid refresh token" }, { status: 401 }),
    })

    expect(await loadSession()).toBeNull()

    expect(calls("POST /api/v1/auth/refresh")).toHaveLength(1)
    vi.restoreAllMocks()
  })
})

describe("startSession and endSession", () => {
  it("startSession keeps the token in memory and the hint in storage, never the token", () => {
    startSession("tok-1")

    expect(getAccessToken()).toBe("tok-1")
    expect(localStorage.getItem("shorty.session")).toBe("1")
    expect(JSON.stringify({ ...localStorage })).not.toContain("tok-1")
  })

  it("endSession forgets both", () => {
    startSession("tok-1")

    endSession()

    expect(getAccessToken()).toBeUndefined()
    expect(localStorage.getItem("shorty.session")).toBeNull()
  })
})

describe("when the session is lost in the middle of use", () => {
  it("is told once when a refresh after a 401 is refused", async () => {
    setAccessToken("old")
    const lost = vi.fn()
    onSessionLost(lost)
    serve({
      "GET /api/v1/urls": unauthorized,
      "POST /api/v1/auth/refresh": () =>
        json({ detail: "Invalid refresh token" }, { status: 401 }),
    })

    await listLinksApiV1UrlsGet()

    expect(lost).toHaveBeenCalledTimes(1)
  })

  it("is told once, not twice, when two requests are refused together", async () => {
    setAccessToken("old")
    const lost = vi.fn()
    onSessionLost(lost)
    serve({
      "GET /api/v1/urls": unauthorized,
      "POST /api/v1/auth/refresh": async () => {
        await new Promise((done) => setTimeout(done, 20))
        return json({ detail: "Invalid refresh token" }, { status: 401 })
      },
    })

    await Promise.all([listLinksApiV1UrlsGet(), listLinksApiV1UrlsGet()])

    expect(lost).toHaveBeenCalledTimes(1)
  })

  it("is not told when the refresh works", async () => {
    setAccessToken("old")
    const lost = vi.fn()
    onSessionLost(lost)
    serve({
      "GET /api/v1/urls": (request) =>
        request.headers.get("Authorization") === "Bearer new"
          ? json([])
          : unauthorized(),
      "POST /api/v1/auth/refresh": () =>
        json({ access_token: "new", token_type: "bearer" }),
    })

    await listLinksApiV1UrlsGet()

    expect(lost).not.toHaveBeenCalled()
  })

  it("is not told about a 401 while signed out (nothing was lost)", async () => {
    const lost = vi.fn()
    onSessionLost(lost)
    serve({ "GET /api/v1/urls": unauthorized })

    await listLinksApiV1UrlsGet()

    expect(lost).not.toHaveBeenCalled()
  })
})

describe("loadSession when the Account cannot be read after a good refresh", () => {
  it.each([[503], [429], [401]])(
    "/me answering %i means signed out, not an error",
    async (status) => {
      startSession("earlier")
      serve({
        "POST /api/v1/auth/refresh": () =>
          json({ access_token: "abc", token_type: "bearer" }),
        "GET /api/v1/auth/me": () => json({ detail: "x" }, { status }),
      })

      expect(await loadSession()).toBeNull()
    }
  )
})
