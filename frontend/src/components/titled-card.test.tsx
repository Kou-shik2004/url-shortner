import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { TitledCard } from "./titled-card"

describe("TitledCard", () => {
  it("titles the card with a heading of the level the page needs (h2 unless told otherwise)", () => {
    render(<TitledCard title="Shorten a URL">content</TitledCard>)

    expect(
      screen.getByRole("heading", { level: 2, name: "Shorten a URL" })
    ).toBeInTheDocument()
    expect(screen.getByText("content")).toBeInTheDocument()
  })

  it("a page whose main content is the card (Log in) makes it the h1", () => {
    render(
      <TitledCard title="Log in" level={1}>
        content
      </TitledCard>
    )

    expect(
      screen.getByRole("heading", { level: 1, name: "Log in" })
    ).toBeInTheDocument()
  })
})
