import { render, screen, within } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { Features } from "./features"

describe("Features", () => {
  it("is the target of the header's Features link (#features)", () => {
    const { container } = render(<Features />)

    expect(container.querySelector("section#features")).not.toBeNull()
  })

  it("has a heading for the section and one for each of the five cards", () => {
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
      "A short URL for any long one",
      "No account needed",
      "Keep short URLs as long as you like",
      "Know how often a short URL is opened",
      "Opens straight away",
    ])
  })

  it("only states facts of the spec: 7-character code, 2048 characters, 10 days", () => {
    render(<Features />)

    expect(
      screen.getByText(
        "Every short URL is a 7-character code. Paste a URL of up to 2048 characters and get one back."
      )
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        "A short URL you make without signing in works for 10 days."
      )
    ).toBeInTheDocument()
  })

  it("labels every made-up sample as an example, so none is read as real", () => {
    render(<Features />)

    for (const title of [
      "A short URL for any long one",
      "Know how often a short URL is opened",
    ]) {
      const card = screen
        .getByRole("heading", { name: title })
        .closest("article")!
      expect(within(card).getByText("Example")).toBeInTheDocument()
    }
  })

  it("describes the 10-day timeline for a screen reader with 10 days drawn", () => {
    render(<Features />)

    const timeline = screen.getByRole("img", {
      name: "A short URL made without an account works on days 1 to 10 and then expires.",
    })
    expect(timeline.querySelectorAll("[data-day]")).toHaveLength(10)
  })
})
