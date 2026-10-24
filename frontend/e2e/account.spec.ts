import { expect, test, type Page } from "@playwright/test"

import { resetRateLimit } from "./reset.ts"
import {
  DESTINATION,
  PASSWORD,
  uniqueEmail,
  withOutsideSite,
} from "./support.ts"

// Runs in a real browser against the real API, Postgres and Redis. Every test makes its own
// Account (emails e2e-*, removed by global teardown). Sign-up is limited to 3 requests a minute,
// log in to 5, so the limiter is reset before each test.
withOutsideSite()
test.beforeEach(() => resetRateLimit())

const email = (page: Page) => page.getByLabel("Email")
const password = (page: Page) => page.getByLabel("Password")

async function signUp(page: Page, address = uniqueEmail()) {
  await page.goto("/signup")
  await email(page).fill(address)
  await password(page).fill(PASSWORD)
  await page.getByRole("button", { name: "Create account" }).click()
  await expect(page).toHaveURL("/dashboard")
  return address
}

async function shortenOnDashboard(page: Page, url = DESTINATION) {
  await page.getByLabel("Long URL").fill(url)
  await page.getByRole("button", { name: "Shorten URL" }).click()
  const short = page.getByRole("textbox", { name: "Short URL", exact: true })
  await expect(short).toBeVisible()
  return short.inputValue()
}

test("sign up, make a link, open it 3 times, see 3 clicks, stay signed in, delete it, log out", async ({
  page,
  request,
  context,
}) => {
  const address = await signUp(page)

  // The dashboard starts empty and says what to do.
  await expect(
    page.getByRole("heading", { level: 1, name: "Dashboard" })
  ).toBeVisible()
  await expect(page.getByText("No short URLs yet")).toBeVisible()
  await expect(page.getByText(address)).toBeVisible()

  // Nothing secret is readable by the page: no token in storage, and the refresh cookie is httpOnly.
  const storage = await page.evaluate(() =>
    JSON.stringify([
      { ...localStorage },
      { ...sessionStorage },
      document.cookie,
    ])
  )
  expect(storage).not.toContain("eyJ") // every JWT starts with this
  expect(storage).not.toContain("refresh_token")
  const refreshCookie = (await context.cookies()).find(
    (cookie) => cookie.name === "refresh_token"
  )
  expect(refreshCookie).toMatchObject({
    httpOnly: true,
    secure: true,
    sameSite: "Lax",
    path: "/api/v1/auth",
  })

  // A link made while signed in belongs to the Account and never expires.
  const shortUrl = await shortenOnDashboard(page)
  await expect(page.getByText("This short URL does not expire.")).toBeVisible()
  const code = shortUrl.slice(-7)
  const row = page.getByRole("row", { name: new RegExp(code) })
  await expect(row).toBeVisible()
  await expect(row.getByRole("cell", { name: "0", exact: true })).toBeVisible()

  // Open it 3 times (each a real redirect that counts a Click), then look again.
  for (let opened = 0; opened < 3; opened++) {
    expect((await request.get(shortUrl, { maxRedirects: 0 })).status()).toBe(
      302
    )
  }
  await page.reload()
  await expect(page.getByText(address)).toBeVisible() // still signed in: the silent refresh worked
  await expect(row.getByRole("cell", { name: "3", exact: true })).toBeVisible()
  await expect(row.getByRole("cell", { name: DESTINATION })).toBeVisible()

  // Delete asks first; the row goes and stays gone.
  await row.getByRole("button", { name: /^Delete/ }).click()
  await expect(page.getByRole("alertdialog")).toContainText(
    `${code} will stop working. This cannot be undone.`
  )
  await page
    .getByRole("alertdialog")
    .getByRole("button", { name: "Delete", exact: true })
    .click()
  await expect(row).toHaveCount(0)
  await expect(page.getByText("No short URLs yet")).toBeVisible()
  // The server deletes in the background and says 202: "a few seconds" at most.
  await expect
    .poll(
      async () => (await request.get(shortUrl, { maxRedirects: 0 })).status(),
      { timeout: 10_000 }
    )
    .toBe(404)
  await page.reload()
  await expect(page.getByText("No short URLs yet")).toBeVisible()

  // Log out: back on the home page, and the dashboard is closed again, even after a reload.
  await page.getByRole("button", { name: "Log out" }).click()
  await expect(page).toHaveURL("/")
  await expect(page.getByRole("link", { name: "Log in" }).first()).toBeVisible()
  await page.goto("/dashboard")
  await expect(page).toHaveURL("/login")
  await page.reload()
  await expect(
    page.getByRole("link", { name: "Sign up" }).first()
  ).toBeVisible()
  await expect(page.getByText(address)).toHaveCount(0)
})

test("a very long Long URL is cut off in the table and does not make the page scroll sideways", async ({
  page,
}) => {
  await signUp(page)
  await shortenOnDashboard(page, `${DESTINATION}${"a".repeat(300)}`)
  await page.getByRole("button", { name: "Shorten another URL" }).click()
  await page.reload()
  await expect(page.getByRole("row")).toHaveCount(2) // the header and the link

  const table = page.locator('[data-slot="table-container"]')
  expect(
    await table.evaluate(
      (element) => element.scrollWidth <= element.clientWidth
    )
  ).toBe(true)
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth
    )
  ).toBe(true)
})

test("log in with the right password goes to the dashboard; with a wrong one it says so", async ({
  page,
  request,
}) => {
  const address = uniqueEmail()
  expect(
    (
      await request.post("/api/v1/auth/signup", {
        data: { email: address, password: PASSWORD },
      })
    ).status()
  ).toBe(201)

  await page.goto("/login")
  await expect(
    page.getByRole("heading", { level: 1, name: "Log in" })
  ).toBeVisible()
  await email(page).fill(address)
  await password(page).fill("not-the-password")
  await page.getByRole("button", { name: "Log in" }).click()
  await expect(page.getByText("Could not log in")).toBeVisible()
  await expect(
    page.getByText(
      "The email or the password is wrong. Check them and try again."
    )
  ).toBeVisible()
  await expect(email(page)).toHaveValue(address)

  await password(page).fill(PASSWORD)
  await page.getByRole("button", { name: "Log in" }).click()
  await expect(page).toHaveURL("/dashboard")
  await expect(page.getByText(address)).toBeVisible()
})

test("the email is not case sensitive, and spaces around it do not matter", async ({
  page,
  request,
}) => {
  const address = uniqueEmail()
  await request.post("/api/v1/auth/signup", {
    data: { email: address, password: PASSWORD },
  })

  await page.goto("/login")
  // Pasted with spaces around it: <input type=email> removes them, so none reach the server.
  await email(page).fill(`  ${address.toUpperCase()}  `)
  await password(page).fill(PASSWORD)
  await page.getByRole("button", { name: "Log in" }).click()

  await expect(page).toHaveURL("/dashboard")
  await expect(page.getByText(address)).toBeVisible() // shown in lowercase, as the server keeps it
})

test.describe("sign up mistakes", () => {
  test("a short password is stopped on the page, without a request", async ({
    page,
  }) => {
    let sent = false
    page.on(
      "request",
      (request) =>
        request.url().includes("/api/v1/auth/signup") && (sent = true)
    )
    await page.goto("/signup")
    await email(page).fill(uniqueEmail())
    await password(page).fill("1234567")

    await page.getByRole("button", { name: "Create account" }).click()

    await expect(
      page.getByText("Use a password of 8 to 128 characters.")
    ).toBeVisible()
    expect(sent).toBe(false)
  })

  test("an email that is taken is said under the email field", async ({
    page,
    request,
  }) => {
    const address = uniqueEmail()
    await request.post("/api/v1/auth/signup", {
      data: { email: address, password: PASSWORD },
    })
    await page.goto("/signup")
    await email(page).fill(address)
    await password(page).fill(PASSWORD)

    await page.getByRole("button", { name: "Create account" }).click()

    await expect(
      page.getByText(
        "An account with this email already exists. Log in instead."
      )
    ).toBeVisible()
    await expect(email(page)).toHaveAttribute("aria-invalid", "true")
    await expect(page).toHaveURL("/signup")
  })

  test("too many attempts: an alert says how long to wait", async ({
    page,
    request,
  }) => {
    for (let attempt = 0; attempt < 4; attempt++) {
      await request.post("/api/v1/auth/signup", {
        data: { email: uniqueEmail(), password: PASSWORD },
      })
    }
    await page.goto("/signup")
    await email(page).fill(uniqueEmail())
    await password(page).fill(PASSWORD)

    await page.getByRole("button", { name: "Create account" }).click()

    await expect(page.getByText("Too many attempts")).toBeVisible()
    await expect(page.getByText(/^Try again in \d+ seconds?\.$/)).toBeVisible()
  })
})

test.describe("who may see which page", () => {
  test("a signed-out visitor is sent from the dashboard to Log in, before it asks for any links", async ({
    page,
  }) => {
    let askedForLinks = false
    page.on(
      "request",
      (request) =>
        request.url().includes("/api/v1/urls") && (askedForLinks = true)
    )

    await page.goto("/dashboard")

    await expect(page).toHaveURL("/login")
    expect(askedForLinks).toBe(false)
  })

  test("a signed-in Account is sent from Log in and Sign up to the dashboard", async ({
    page,
  }) => {
    await signUp(page)

    await page.goto("/login")
    await expect(page).toHaveURL("/dashboard")
    await page.goto("/signup")
    await expect(page).toHaveURL("/dashboard")
  })

  test("the home page knows an Account: links never expire, and the sign-up call to action is gone", async ({
    page,
  }) => {
    await signUp(page)

    await page.goto("/")

    await expect(
      page.getByText(
        "You are signed in, so the short URLs you make never expire."
      )
    ).toBeVisible()
    await expect(
      page.getByRole("heading", {
        name: "Keep your short URLs. Make an account.",
      })
    ).toHaveCount(0)
    await page.getByLabel("Long URL").fill(DESTINATION)
    await page.getByRole("button", { name: "Shorten URL" }).click()
    await expect(
      page.getByText("This short URL does not expire.")
    ).toBeVisible()
  })
})

test.describe("staying signed in", () => {
  test("a refused access token is refreshed silently and the request is repeated", async ({
    page,
  }) => {
    await signUp(page)
    // Let the dashboard finish loading first: its own list request must not hit the trap below, and
    // a reload while a refresh is running would send a cookie the server has just replaced.
    await expect(page.getByText("No short URLs yet")).toBeVisible()
    let refreshes = 0
    page.on(
      "request",
      (request) => request.url().includes("/api/v1/auth/refresh") && refreshes++
    )
    let refused = false
    await page.route("**/api/v1/urls", (route) => {
      if (route.request().method() !== "GET" || refused) return route.continue()
      refused = true // the first list request: the token "expired"
      return route.fulfill({
        status: 401,
        json: { detail: "Not authenticated" },
      })
    })

    await page.reload()

    await expect(page.getByText("No short URLs yet")).toBeVisible()
    await expect(page.getByRole("button", { name: "Log out" })).toBeVisible()
    // One refresh when the page opened, one more after the 401.
    expect(refreshes).toBe(2)
  })

  test("a refresh that is refused in the middle of use means signed out, everywhere on the page", async ({
    page,
  }) => {
    const address = await signUp(page)
    await page.route("**/api/v1/auth/refresh", (route) =>
      route.fulfill({ status: 401, json: { detail: "Invalid refresh token" } })
    )
    await page.route("**/api/v1/urls", (route) =>
      route.request().method() === "GET"
        ? route.fulfill({ status: 401, json: { detail: "Not authenticated" } })
        : route.continue()
    )

    // Making a link reloads the list; the list is refused and the refresh is refused too. (Enter,
    // not a click: the page leaves while the click is still being checked, and a click would retry.)
    await page.getByLabel("Long URL").fill(DESTINATION)
    await page.getByLabel("Long URL").press("Enter")

    await expect(page).toHaveURL("/login")
    await expect(
      page.getByRole("link", { name: "Sign up" }).first()
    ).toBeVisible()
    await expect(page.getByText(address)).toHaveCount(0)
    // Still on the Log in page after navigating inside the app: nobody is considered signed in.
    await page.getByRole("link", { name: "Shorty" }).click()
    await page.getByRole("link", { name: "Log in" }).first().click()
    await expect(page).toHaveURL("/login")
  })

  test("a refresh answered with 503 (the general Redis is down) means signed out", async ({
    page,
  }) => {
    await signUp(page)
    await page.route("**/api/v1/auth/refresh", (route) =>
      route.fulfill({
        status: 503,
        json: { detail: "Refresh is unavailable right now" },
      })
    )

    await page.goto("/dashboard")

    await expect(page).toHaveURL("/login")
    await expect(email(page)).toBeVisible()
  })

  test("a visitor who never signed in sends no refresh request and sees no errors", async ({
    page,
  }) => {
    const consoleErrors: string[] = []
    page.on(
      "console",
      (message) =>
        message.type() === "error" && consoleErrors.push(message.text())
    )
    let refreshes = 0
    page.on(
      "request",
      (request) => request.url().includes("/api/v1/auth/refresh") && refreshes++
    )

    await page.goto("/")
    await expect(
      page.getByRole("link", { name: "Sign up" }).first()
    ).toBeVisible()

    expect(refreshes).toBe(0)
    expect(consoleErrors).toEqual([])
  })
})

test.describe("the landing page", () => {
  const FEATURES_TITLE = "What you get with Shorty"
  const card = (page: Page, title: string) =>
    page.locator("article").filter({
      has: page.getByRole("heading", { level: 3, name: title }),
    })
  const style = (page: Page, title: string, property: string) =>
    card(page, title).evaluate(
      (element, name) => getComputedStyle(element).getPropertyValue(name),
      property
    )

  test("the sections are there and the Features link goes to them", async ({
    page,
  }) => {
    await page.goto("/")
    await expect(
      page.getByRole("heading", { level: 2, name: FEATURES_TITLE })
    ).toBeVisible()
    for (const title of [
      "No account needed",
      "All your short URLs in one place",
      "Analytics",
    ]) {
      await expect(
        page.getByRole("heading", { level: 3, name: title })
      ).toBeVisible()
    }

    await page
      .getByRole("banner")
      .getByRole("link", { name: "Features" })
      .click()

    await expect(page).toHaveURL(/#features$/)
    await expect(
      page.getByRole("heading", { level: 2, name: FEATURES_TITLE })
    ).toBeInViewport()
  })

  test("the page and the cards use the warm ink colours of the design", async ({
    page,
  }) => {
    await page.goto("/")
    await expect(card(page, "Analytics")).toBeVisible()

    // #14110d and #1e1a14 (DESIGN.md), as the browser reports them.
    expect(
      await page.evaluate(() => getComputedStyle(document.body).backgroundColor)
    ).toBe("rgb(20, 17, 13)")
    expect(await style(page, "Analytics", "background-color")).toBe(
      "rgb(30, 26, 20)"
    )
  })

  test("a card pops out under the mouse: it rises, grows and lights its border", async ({
    page,
  }) => {
    await page.goto("/")
    const title = "All your short URLs in one place"
    await expect(card(page, title)).toBeVisible()
    expect(await style(page, title, "translate")).toBe("none")
    expect(await style(page, title, "scale")).toBe("none")

    await card(page, title).hover()

    // The transition takes 200 ms, so wait for the end state instead of sleeping.
    await expect
      .poll(() => style(page, title, "border-top-color"))
      .toBe("rgb(245, 184, 61)")
    // 8 px higher and 3% larger (Tailwind sets the `translate` and `scale` properties, not `transform`).
    await expect.poll(() => style(page, title, "translate")).toBe("0px -8px")
    expect(await style(page, title, "scale")).toBe("1.03")
    // #29231a, the raised surface, and the shadow of DESIGN.md (Elevation).
    expect(await style(page, title, "background-color")).toBe("rgb(41, 35, 26)")
    expect(await style(page, title, "box-shadow")).toContain(
      "rgba(0, 0, 0, 0.5) 0px 18px 40px 0px"
    )
    // The card next to it stays where it was.
    expect(await style(page, "Analytics", "translate")).toBe("none")
    expect(await style(page, "Analytics", "scale")).toBe("none")
    expect(await style(page, "Analytics", "border-top-color")).not.toBe(
      "rgb(245, 184, 61)"
    )
  })

  test("a popped card stays popped while the pointer rests on the lower edge it started on", async ({
    page,
  }) => {
    await page.goto("/")
    const title = "All your short URLs in one place"
    const resting = (await card(page, title).boundingBox())!

    // The card rises and grows, so its own bottom edge moves up. The pointer sits 2 px above the
    // bottom edge the card had at rest: it must not fall off the card and start a flicker.
    await page.mouse.move(resting.x + resting.width / 2, resting.y + 40)
    await expect.poll(() => style(page, title, "translate")).toBe("0px -8px")
    await page.mouse.move(
      resting.x + resting.width / 2,
      resting.y + resting.height - 2
    )
    for (let sample = 0; sample < 6; sample++) {
      await page.waitForTimeout(150)
      expect(await style(page, title, "translate")).toBe("0px -8px")
    }
  })

  test("a touch screen has no hover, so a tapped card does not pop", async ({
    browser,
  }) => {
    const context = await browser.newContext({
      hasTouch: true,
      isMobile: true,
      viewport: { width: 390, height: 844 },
    })
    const page = await context.newPage()
    await page.goto("/")
    const title = "No account needed"
    await expect(card(page, title)).toBeVisible()

    await card(page, title).tap()
    await page.waitForTimeout(400)

    expect(await style(page, title, "translate")).toBe("none")
    expect(await style(page, title, "scale")).toBe("none")
    await context.close()
  })

  test("with reduced motion a hovered card lights its border and does not move", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" })
    await page.goto("/")
    const title = "No account needed"
    await expect(card(page, title)).toBeVisible()

    await card(page, title).hover()

    await expect
      .poll(() => style(page, title, "border-top-color"))
      .toBe("rgb(245, 184, 61)")
    expect(await style(page, title, "translate")).toBe("none")
    expect(await style(page, title, "scale")).toBe("none")
  })

  test("the call to action leads to Sign up", async ({ page }) => {
    await page.goto("/")

    await page
      .getByRole("region", { name: "Keep your short URLs. Make an account." })
      .getByRole("link", { name: "Sign up" })
      .click()

    await expect(page).toHaveURL("/signup")
  })

  for (const width of [390, 768, 1024, 1280, 1440, 1920]) {
    test(`no horizontal scrolling at ${width}px wide`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 })
      await page.goto("/")
      await expect(
        page.getByRole("heading", { level: 2, name: FEATURES_TITLE })
      ).toBeVisible()

      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth
        )
      ).toBe(true)
    })
  }
})

test.describe("page titles", () => {
  test("every page has its own title, also after moving between pages inside the app", async ({
    page,
  }) => {
    await page.goto("/")
    await expect(page).toHaveTitle("Shorty: paste a long URL, get a short one")

    const header = page.getByRole("navigation", { name: "Main" })
    await header.getByRole("link", { name: "Log in" }).click()
    await expect(page).toHaveTitle("Log in - Shorty")

    await header.getByRole("link", { name: "Sign up" }).click()
    await expect(page).toHaveTitle("Sign up - Shorty")

    await signUp(page)
    await expect(page).toHaveTitle("Dashboard - Shorty")

    await page.getByRole("link", { name: "Shorty" }).click()
    await expect(page).toHaveTitle("Shorty: paste a long URL, get a short one")
  })

  test("a page opened directly has its title too", async ({ page }) => {
    await page.goto("/login")
    await expect(page).toHaveTitle("Log in - Shorty")
    await page.goto("/signup")
    await expect(page).toHaveTitle("Sign up - Shorty")
  })
})

test.describe("the icon buttons of the dashboard", () => {
  test("the word shows under the mouse and on Tab; Copy then says Copied", async ({
    page,
  }) => {
    await signUp(page)
    const short = await shortenOnDashboard(page)
    await page.getByRole("button", { name: "Shorten another URL" }).click()
    await page.reload()
    const row = page.getByRole("row", { name: new RegExp(short.slice(-7)) })
    const tip = (word: string) =>
      page.locator('[data-slot="tooltip-content"]', { hasText: word })

    await row.getByRole("button", { name: /^Copy / }).hover()
    await expect(tip("Copy")).toBeVisible()

    await row.getByRole("button", { name: /^Copy / }).click()
    await expect(tip("Copied")).toBeVisible()
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
      short
    )

    await page.mouse.move(0, 0)
    await row.getByRole("link").focus()
    await page.keyboard.press("Tab")
    await page.keyboard.press("Tab")
    await expect(row.getByRole("button", { name: /^Delete / })).toBeFocused()
    await expect(tip("Delete")).toBeVisible()
  })

  test("Delete through the icon still asks first and then removes the row", async ({
    page,
  }) => {
    await signUp(page)
    const short = await shortenOnDashboard(page)
    await page.getByRole("button", { name: "Shorten another URL" }).click()
    await page.reload()
    const row = page.getByRole("row", { name: new RegExp(short.slice(-7)) })

    await row.getByRole("button", { name: /^Delete / }).click()
    await expect(page.getByText("Delete this short URL?")).toBeVisible()
    await page.getByRole("button", { name: "Delete", exact: true }).click()

    await expect(row).toHaveCount(0)
  })
})
