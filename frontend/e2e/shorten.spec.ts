import { createServer, type Server } from "node:http"

import { expect, test, type Page } from "@playwright/test"

// Runs in a real browser against the real API. The API rejects `localhost` (its own public host
// name) as a destination, so tests shorten URLs on 127.0.0.1. A small server on that host plays
// the outside website, so a redirect lands on a real page.
const OUTSIDE_SITE_PORT = 5199
const DESTINATION = `http://127.0.0.1:${OUTSIDE_SITE_PORT}/`
const DESTINATION_PAGE = "Destination reached"
let outsideSite: Server

test.beforeAll(async () => {
  outsideSite = createServer((_request, response) => {
    response.setHeader("content-type", "text/html")
    response.end(`<h1>${DESTINATION_PAGE}</h1>`)
  })
  await new Promise<void>((done) =>
    outsideSite.listen(OUTSIDE_SITE_PORT, "127.0.0.1", done)
  )
})

test.afterAll(async () => {
  await new Promise((done) => outsideSite.close(done))
})
const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
]

// The Expiry the page must show for a link made at `moment`: exactly 10 days later, in UTC (the
// browser runs in UTC, see playwright.config.ts). Built by hand, not with the app's formatter.
function expectedExpiry(moment: number) {
  const expires = new Date(moment + 10 * 24 * 60 * 60 * 1000)
  const hh = String(expires.getUTCHours()).padStart(2, "0")
  const mm = String(expires.getUTCMinutes()).padStart(2, "0")
  return `Expires ${expires.getUTCDate()} ${MONTHS[expires.getUTCMonth()]} ${expires.getUTCFullYear()} at ${hh}:${mm}.`
}

// A URL of exactly `length` characters on the allowed host.
const urlOfLength = (length: number) =>
  DESTINATION + "a".repeat(length - DESTINATION.length)

const longUrl = (page: Page) => page.getByLabel("Long URL")
const shortField = (page: Page) =>
  page.getByRole("textbox", { name: "Short URL", exact: true })
const shorten = (page: Page) =>
  page.getByRole("button", { name: "Shorten URL" })

async function shortenUrl(page: Page, url: string) {
  await page.goto("/")
  await longUrl(page).fill(url)
  await shorten(page).click()
}

test.describe("a Creator shortens a URL", () => {
  test("paste, shorten, see the Short URL and its Expiry, copy it, start again", async ({
    page,
  }) => {
    const consoleErrors: string[] = []
    page.on(
      "console",
      (message) =>
        message.type() === "error" && consoleErrors.push(message.text())
    )
    page.on("pageerror", (error) => consoleErrors.push(error.message))
    await page.goto("/")
    await expect(longUrl(page)).toBeFocused()
    // Regression: the card once collapsed to 34px at the far right. At 1280px wide its column is 528px.
    const card = await page.locator('[data-slot="card"]').boundingBox()
    expect(card!.width).toBeGreaterThan(480)
    // DESIGN.md typography: labels are 14px / 600, URLs are 16px.
    await expect(page.locator('label[for="long-url"]')).toHaveCSS(
      "font-weight",
      "600"
    )
    await expect(page.locator('label[for="long-url"]')).toHaveCSS(
      "font-size",
      "14px"
    )
    await expect(longUrl(page)).toHaveCSS("font-size", "16px")

    const before = Date.now()
    await longUrl(page).fill(DESTINATION)
    await shorten(page).click()
    const after = Date.now()

    const short = shortField(page)
    await expect(short).toHaveValue(
      /^http:\/\/localhost:8000\/api\/v1\/urls\/[0-9a-zA-Z]{7}$/
    )
    const shortUrl = await short.inputValue()
    await expect(page.getByLabel("Long URL")).toHaveValue(DESTINATION)
    // The page may run a minute later than the request; accept the minute before or after.
    const expiry = page.getByText(/^Expires .* at \d\d:\d\d\.$/)
    await expect(expiry).toHaveText(
      new RegExp(
        `^(${[expectedExpiry(before), expectedExpiry(after)].map((s) => s.replace(/\./g, "\\.")).join("|")})$`
      )
    )
    await expect(page.getByRole("link", { name: "Visit URL" })).toHaveAttribute(
      "href",
      shortUrl
    )
    // Visit URL and Copy are the same kind of control: both show the field-edge grey (#697078).
    for (const control of [
      page.getByRole("link", { name: "Visit URL" }),
      page.getByRole("button", { name: "Copy", exact: true }),
    ]) {
      await expect(control).toHaveCSS("border-top-color", "rgb(105, 112, 120)")
    }
    // The cursor moved to the Short URL when the result appeared.
    await expect(short).toBeFocused()

    await page.getByRole("button", { name: "Copy", exact: true }).click()
    await expect(page.getByRole("button", { name: "Copied" })).toBeVisible()
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
      shortUrl
    )

    await page.getByRole("button", { name: "Shorten another URL" }).click()
    await expect(longUrl(page)).toHaveValue("")
    await expect(longUrl(page)).toBeFocused()
    expect(consoleErrors).toEqual([])
  })

  test.describe("a Short URL leads to the Destination URL", () => {
    let shortUrl = ""

    // Its own link, made by the API: a test must not depend on another test's result (Playwright
    // restarts its worker after a failure and drops what an earlier test left behind).
    test.beforeAll(async ({ playwright }) => {
      const api = await playwright.request.newContext({
        baseURL: "http://localhost:5173",
      })
      const response = await api.post("/api/v1/urls", {
        data: { url: DESTINATION },
      })
      expect(response.status()).toBe(201)
      shortUrl = ((await response.json()) as { short_url: string }).short_url
      await api.dispose()
    })

    test("opening the Short URL redirects to the Destination URL", async ({
      page,
      request,
    }) => {
      const raw = await request.get(shortUrl, { maxRedirects: 0 })
      expect(raw.status()).toBe(302)
      expect(raw.headers()["location"]).toBe(DESTINATION)

      await page.goto(shortUrl)

      await expect(page).toHaveURL(DESTINATION)
      await expect(
        page.getByRole("heading", { name: DESTINATION_PAGE })
      ).toBeVisible()
    })

    test("the dev server maps /{Short Code} to the redirect, like the Vercel rewrite", async ({
      page,
      request,
    }) => {
      const code = shortUrl.slice(-7)
      const raw = await request.get(`/${code}`, { maxRedirects: 0 })
      expect(raw.status()).toBe(302)
      expect(raw.headers()["location"]).toBe(DESTINATION)

      await page.goto(`/${code}`)

      await expect(page).toHaveURL(DESTINATION)
      await expect(
        page.getByRole("heading", { name: DESTINATION_PAGE })
      ).toBeVisible()
    })

    test.describe("paths that are not exactly a 7-character Short Code stay with the app", () => {
      for (const path of ["/abcdef", "/abcdefgh"]) {
        test(path, async ({ request }) => {
          const response = await request.get(path)

          expect(response.status()).toBe(200)
          expect(response.headers()["content-type"]).toContain("text/html")
        })
      }
    })
  })
})

test.describe("the page explains a bad URL and stays usable", () => {
  const cases = [
    [
      "not a url",
      "not a url",
      "That is not a URL. Paste one that starts with http:// or https://.",
    ],
    [
      "a javascript: URL",
      "javascript:alert(1)",
      "Only http:// and https:// URLs can be shortened.",
    ],
    [
      "this service's own host",
      "http://localhost:8000/x",
      "That URL already points to this site. Paste a different one.",
    ],
    [
      "2049 characters",
      urlOfLength(2049),
      "That URL is too long. The limit is 2048 characters.",
    ],
  ] as const

  for (const [name, input, message] of cases) {
    test(name, async ({ page }) => {
      await shortenUrl(page, input)

      await expect(page.getByText(message)).toBeVisible()
      await expect(longUrl(page)).toHaveValue(input)
      await expect(longUrl(page)).toHaveAttribute("aria-invalid", "true")
      await expect(shorten(page)).toBeEnabled()
      // Focused and invalid: the edge is the error red (#ff7a6e), never the amber focus color.
      await longUrl(page).focus()
      await expect(longUrl(page)).toHaveCSS(
        "border-top-color",
        "rgb(255, 122, 110)"
      )
    })
  }

  test("after an error, fixing the URL works", async ({ page }) => {
    await shortenUrl(page, "not a url")
    await expect(page.getByText(/^That is not a URL/)).toBeVisible()

    await longUrl(page).fill(DESTINATION)
    await expect(page.getByText(/^That is not a URL/)).toHaveCount(0)
    await shorten(page).click()

    await expect(shortField(page)).toHaveValue(/urls\/[0-9a-zA-Z]{7}$/)
  })

  test("2048 characters is accepted", async ({ page }) => {
    await shortenUrl(page, urlOfLength(2048))

    await expect(shortField(page)).toHaveValue(/urls\/[0-9a-zA-Z]{7}$/)
  })

  test("an empty field is stopped on the page", async ({ page }) => {
    let sent = false
    page.on(
      "request",
      (request) => request.url().includes("/api/v1/urls") && (sent = true)
    )
    await page.goto("/")

    await shorten(page).click()

    await expect(page.getByText("Paste a URL to shorten.")).toBeVisible()
    expect(sent).toBe(false)
  })
})

test.describe("problems that are not about the URL", () => {
  test("the network fails", async ({ page }) => {
    await page.route("**/api/v1/urls", (route) => route.abort())

    await shortenUrl(page, DESTINATION)

    await expect(page.getByText("Cannot reach the server")).toBeVisible()
    await expect(
      page.getByText("Check your connection and try again.")
    ).toBeVisible()
    await expect(longUrl(page)).toHaveValue(DESTINATION)
  })

  test("the server fails", async ({ page }) => {
    await page.route("**/api/v1/urls", (route) =>
      route.fulfill({
        status: 500,
        json: { detail: "No unique Short Code after several attempts" },
      })
    )

    await shortenUrl(page, DESTINATION)

    await expect(page.getByText("Something went wrong")).toBeVisible()
  })
})

// Last on purpose: it uses up the rate limit of this client, which global teardown resets.
test("too many requests: an alert says how long to wait", async ({
  page,
  request,
}) => {
  let limited = false
  for (let attempt = 0; attempt < 15 && !limited; attempt++) {
    const response = await request.post("/api/v1/urls", {
      data: { url: DESTINATION },
    })
    limited = response.status() === 429
  }
  expect(limited).toBe(true)

  await shortenUrl(page, DESTINATION)

  await expect(page.getByText("Too many requests")).toBeVisible()
  const message = await page
    .getByText(
      /^You have shortened too many URLs\. Try again in \d+ seconds?\.$/
    )
    .innerText()
  const seconds = Number(/in (\d+) second/.exec(message)![1])
  expect(seconds).toBeGreaterThanOrEqual(1)
  expect(seconds).toBeLessThanOrEqual(60)
  await expect(longUrl(page)).toHaveValue(DESTINATION)
  await expect(shorten(page)).toBeEnabled()
})
