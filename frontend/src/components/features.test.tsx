import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { Features } from "./features"

describe("Features", () => {
  it("is the target of the header's Features link (#features)", () => {
    const { container } = render(<Features />)

    expect(container.querySelector("section#features")).not.toBeNull()
  })

  it("has a heading for the section and one for each of the three cards, in order", () => {
    render(<Features />)

    expect(
      screen.getByRole("heading", {
        level: 2,
        name: "What you get with Shorty",
      })
    ).toBeInTheDocument()
    const cards = screen
      .getAllByRole("heading", { level: 3 })
      .map((heading) => heading.textContent)
    expect(cards).toEqual([
      "No account needed",
      "All your short URLs in one place",
      "Analytics",
    ])
  })

  it("says what each card says, word for word", () => {
    render(<Features />)

    expect(
      screen.getByText(
        "A short URL you make without signing in works for 10 days."
      )
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        "With an account your short URLs never expire. See all of them in one list and delete the ones you no longer want."
      )
    ).toBeInTheDocument()
    expect(
      screen.getByText("See how many times each short URL has been opened.")
    ).toBeInTheDocument()
  })

  it("has no number except the 10 days the Creator approved, and no made-up sample", () => {
    const { container } = render(<Features />)

    const text = container.textContent ?? ""
    expect(text.replace("10 days", "")).not.toMatch(/\d/)
    expect(text).not.toMatch(/example/i)
  })

  it("holds no link or button, so no card takes a Tab stop (the pop is a hover effect only)", () => {
    const { container } = render(<Features />)

    expect(
      container.querySelectorAll("a, button, input, [tabindex]")
    ).toHaveLength(0)
  })
})
