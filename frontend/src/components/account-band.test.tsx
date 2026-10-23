import { screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { renderInApp } from "@/test-utils"
import { AccountBand } from "./account-band"

describe("AccountBand", () => {
  it("invites a signed-out visitor to make an account, with a Sign up and a Log in link", async () => {
    await renderInApp(<AccountBand />, null)

    expect(
      await screen.findByRole("heading", {
        level: 2,
        name: "Keep your short URLs. Make an account.",
      })
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        "Your short URLs never expire, and you can see how often each one is opened."
      )
    ).toBeInTheDocument()
    expect(screen.getByRole("link", { name: "Sign up" })).toHaveAttribute(
      "href",
      "/signup"
    )
    expect(screen.getByRole("link", { name: "Log in" })).toHaveAttribute(
      "href",
      "/login"
    )
  })

  it("is not shown to someone who is already signed in", async () => {
    await renderInApp(<AccountBand />, { email: "creator@example.com" })

    expect(
      screen.queryByText("Keep your short URLs. Make an account.")
    ).not.toBeInTheDocument()
  })
})
