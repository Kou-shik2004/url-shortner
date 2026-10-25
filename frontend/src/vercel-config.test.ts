import { describe, expect, it } from "vitest"

import vercelJson from "../vercel.json?raw"

// vercel.json is the production twin of the dev proxy in vite.config.ts (ADR 0004). It cannot be
// run here, so the tests check what is written in it: which paths go to the Render backend, what is
// added on the way, and that every other path is left to the app.
type Transform = {
  type: string
  op: string
  target: { key: string }
  args: string
  env?: string[]
}
type Route = {
  src: string
  dest: string
  env?: string[]
  transforms?: Transform[]
}
type Rewrite = { source: string; destination: string }
const config = JSON.parse(vercelJson) as {
  routes: Route[]
  rewrites: Rewrite[]
}

// What Vercel does with a path: the first route whose pattern matches it.
const routeFor = (path: string) =>
  config.routes.find((route) => new RegExp(route.src).test(path))
const destinationOf = (path: string) => {
  const route = routeFor(path)
  return route && path.replace(new RegExp(route.src), route.dest)
}

describe("vercel.json: paths that go to the backend on Render", () => {
  it.each([
    ["/api/v1/urls", "${ORIGIN_URL}/api/v1/urls"],
    ["/api/v1/auth/refresh", "${ORIGIN_URL}/api/v1/auth/refresh"],
    ["/api/v1/urls/Ab3dE9f/stats", "${ORIGIN_URL}/api/v1/urls/Ab3dE9f/stats"],
  ])("%s goes to %s", (path, expected) => {
    expect(destinationOf(path)).toBe(expected)
  })

  it.each([
    ["/Ab3dE9f", "${ORIGIN_URL}/api/v1/urls/Ab3dE9f"],
    ["/0000000", "${ORIGIN_URL}/api/v1/urls/0000000"],
    ["/ZZZZZZZ", "${ORIGIN_URL}/api/v1/urls/ZZZZZZZ"],
  ])("the Short Link %s goes to the redirect route %s", (path, expected) => {
    expect(destinationOf(path)).toBe(expected)
  })
})

describe("vercel.json: paths that stay with the app", () => {
  // The Short Code is exactly 7 characters of 0-9, a-z, A-Z (backend constants/links.py).
  it.each([
    "/",
    "/login",
    "/signup",
    "/dashboard",
    "/Ab3dE9", // 6 characters
    "/Ab3dE9fG", // 8 characters
    "/Ab3dE9f/", // a trailing slash is not a Short Link
    "/Ab3d-9f", // a character outside the alphabet
    "/favicon.svg",
    "/assets/index-abc123.js",
    "/api", // not under /api/
    "/apiary",
  ])("%s is not sent to the backend", (path) => {
    expect(routeFor(path)).toBeUndefined()
  })

  it("every other path is answered by the app, so a reload on /dashboard works", () => {
    expect(config.rewrites).toEqual([
      { source: "/(.*)", destination: "/index.html" },
    ])
  })
})

describe("vercel.json: the secret that proves a request came through Vercel", () => {
  it("both routes to the backend add X-Origin-Secret, read from an environment variable", () => {
    expect(config.routes).toHaveLength(2)
    for (const route of config.routes) {
      expect(route.transforms).toEqual([
        {
          type: "request.headers",
          op: "set",
          // The backend reads this exact name (constants/ratelimit.py PROXY_SECRET_HEADER).
          target: { key: "x-origin-secret" },
          args: "$ORIGIN_SECRET",
          env: ["ORIGIN_SECRET"],
        },
      ])
    }
  })

  it("the backend address is an environment variable too, so no address or secret is in the file", () => {
    for (const route of config.routes) {
      expect(route.env).toEqual(["ORIGIN_URL"])
      expect(route.dest.startsWith("${ORIGIN_URL}/api/")).toBe(true)
    }
  })
})
