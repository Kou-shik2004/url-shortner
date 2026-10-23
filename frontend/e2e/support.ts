import { createServer, type Server } from "node:http"

import { test } from "@playwright/test"

// The API rejects `localhost` (its own public host name) as a destination, so tests shorten URLs
// on 127.0.0.1. A small server on that host plays the outside website, so a redirect lands on a
// real page.
export const OUTSIDE_SITE_PORT = 5199
export const DESTINATION = `http://127.0.0.1:${OUTSIDE_SITE_PORT}/`
export const DESTINATION_PAGE = "Destination reached"

// Call once at the top of a spec file: starts the outside website before its tests, stops it after.
export function withOutsideSite() {
  let site: Server
  test.beforeAll(async () => {
    site = createServer((_request, response) => {
      response.setHeader("content-type", "text/html")
      response.end(`<h1>${DESTINATION_PAGE}</h1>`)
    })
    await new Promise<void>((done) =>
      site.listen(OUTSIDE_SITE_PORT, "127.0.0.1", done)
    )
  })
  test.afterAll(async () => {
    await new Promise((done) => site.close(done))
  })
}

let counter = 0
// An email no other test uses; `e2e-` is what reset.ts deletes afterwards.
export const uniqueEmail = () => `e2e-${Date.now()}-${counter++}@example.com`
export const PASSWORD = "correct-horse-battery"
