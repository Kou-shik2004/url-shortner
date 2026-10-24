import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen, waitFor } from "@testing-library/react"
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
import { getAccessToken, setAccessToken } from "@/auth/token"
import { client } from "@/client/client.gen"
import { sessionQueryOptions } from "@/auth/use-session"
import { AuthForm } from "./auth-form"

// A stand-in `fetch` plays the API (real answer shapes, checked against the backend on 2026-10-24);
// the real API is covered by the Playwright tests (e2e/).
const json = (body: unknown, init: ResponseInit) =>
  new Response(JSON.stringify(body), {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  })
const TOKEN = { access_token: "tok-123", token_type: "bearer" }

let fetchMock: Mock<typeof fetch>
let queryClient: QueryClient

beforeEach(() => {
  fetchMock = vi.fn<typeof fetch>()
  client.setConfig({ baseUrl: "http://localhost", fetch: fetchMock })
  queryClient = new QueryClient()
  setAccessToken(undefined)
})
afterEach(() => {
  client.setConfig({ baseUrl: "", fetch: undefined })
  setAccessToken(undefined)
})

function renderForm(mode: "login" | "signup") {
  const onSignedIn = vi.fn()
  render(
    <QueryClientProvider client={queryClient}>
      <AuthForm mode={mode} onSignedIn={onSignedIn} />
    </QueryClientProvider>
  )
  return { user: userEvent.setup(), onSignedIn }
}
const email = () => screen.getByLabelText("Email")
const password = () => screen.getByLabelText("Password")
const submit = (name: string) => screen.getByRole("button", { name })

describe("AuthForm: checks on the page, before anything is sent", () => {
  it("log in with nothing typed: asks for the email and the password, sends nothing", async () => {
    const { user } = renderForm("login")

    await user.click(submit("Log in"))

    expect(screen.getByText("Enter your email.")).toBeInTheDocument()
    expect(screen.getByText("Enter your password.")).toBeInTheDocument()
    expect(email()).toHaveAttribute("aria-invalid", "true")
    expect(password()).toHaveAttribute("aria-invalid", "true")
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it("sign up with a 7-character password: says the rule and sends nothing (it would use up the 3 a minute)", async () => {
    const { user } = renderForm("signup")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "1234567")

    await user.click(submit("Create account"))

    expect(
      screen.getByText("Use a password of 8 to 128 characters.")
    ).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it("typing in a field clears that field's message only", async () => {
    const { user } = renderForm("login")
    await user.click(submit("Log in"))

    await user.type(email(), "a")

    expect(screen.queryByText("Enter your email.")).not.toBeInTheDocument()
    expect(screen.getByText("Enter your password.")).toBeInTheDocument()
  })

  it("puts the cursor in the email field", () => {
    renderForm("login")

    expect(email()).toHaveFocus()
  })

  it("the password is hidden, and the browser is told which kind of password it is", () => {
    renderForm("login")
    expect(password()).toHaveAttribute("type", "password")
    expect(password()).toHaveAttribute("autocomplete", "current-password")
  })

  it("on sign up the browser is told it is a new password", () => {
    renderForm("signup")
    expect(password()).toHaveAttribute("autocomplete", "new-password")
  })
})

describe("AuthForm: the password rule is shown up front on sign up", () => {
  it("sign up says the rule under the password field and links it to the field", () => {
    renderForm("signup")

    const hint = screen.getByText("8 to 128 characters.")
    expect(password()).toHaveAttribute("aria-describedby", hint.id)
    expect(hint.id).not.toBe("")
  })

  it("log in shows no rule (the password may be an old one)", () => {
    renderForm("login")

    expect(screen.queryByText("8 to 128 characters.")).not.toBeInTheDocument()
    expect(password()).not.toHaveAttribute("aria-describedby")
  })

  it("after a failed check the field points at the hint and the error", async () => {
    const { user } = renderForm("signup")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "1234567")

    await user.click(submit("Create account"))

    const hint = screen.getByText("8 to 128 characters.")
    const error = screen.getByText("Use a password of 8 to 128 characters.")
    expect(password().getAttribute("aria-describedby")).toBe(
      `${hint.id} ${error.id}`
    )
  })
})

describe("AuthForm: log in", () => {
  it("sends the email (spaces around it are removed by <input type=email>) and the password as form fields, keeps the token in memory, tells the page", async () => {
    fetchMock.mockResolvedValue(json(TOKEN, { status: 200 }))
    const { user, onSignedIn } = renderForm("login")
    await user.type(email(), "  Creator@Example.com ")
    await user.type(password(), "correct-horse")

    await user.click(submit("Log in"))

    await waitFor(() => expect(onSignedIn).toHaveBeenCalledTimes(1))
    const request = fetchMock.mock.calls[0][0] as Request
    expect(new URL(request.url).pathname).toBe("/api/v1/auth/login")
    expect(request.headers.get("Content-Type")).toBe(
      "application/x-www-form-urlencoded"
    )
    expect(await request.text()).toBe(
      "username=Creator%40Example.com&password=correct-horse"
    )
    expect(getAccessToken()).toBe("tok-123")
    expect(queryClient.getQueryData(sessionQueryOptions.queryKey)).toEqual({
      email: "creator@example.com",
    })
  })

  it("while waiting: the button says what is happening and is disabled", async () => {
    fetchMock.mockReturnValue(new Promise(() => {}))
    const { user } = renderForm("login")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "correct-horse")

    await user.click(submit("Log in"))

    const waiting = await screen.findByRole("button", { name: "Logging in…" })
    expect(waiting).toBeDisabled()
  })

  it("401: an alert says the email or password is wrong, and what was typed stays", async () => {
    fetchMock.mockResolvedValue(
      json({ detail: "Invalid email or password" }, { status: 401 })
    )
    const { user, onSignedIn } = renderForm("login")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "wrong-password")

    await user.click(submit("Log in"))

    expect(await screen.findByText("Could not log in")).toBeInTheDocument()
    expect(
      screen.getByText(
        "The email or the password is wrong. Check them and try again."
      )
    ).toBeInTheDocument()
    expect(email()).toHaveValue("creator@example.com")
    expect(password()).toHaveValue("wrong-password")
    expect(getAccessToken()).toBeUndefined()
    expect(onSignedIn).not.toHaveBeenCalled()
  })

  it("429: an alert says when to try again", async () => {
    fetchMock.mockResolvedValue(
      json(
        { detail: "Too many requests" },
        { status: 429, headers: { "Retry-After": "42" } }
      )
    )
    const { user } = renderForm("login")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "correct-horse")

    await user.click(submit("Log in"))

    expect(await screen.findByText("Too many attempts")).toBeInTheDocument()
    expect(screen.getByText("Try again in 42 seconds.")).toBeInTheDocument()
  })

  it("the alert goes away when the Creator edits a field", async () => {
    fetchMock.mockResolvedValue(
      json({ detail: "Invalid email or password" }, { status: 401 })
    )
    const { user } = renderForm("login")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "wrong-password")
    await user.click(submit("Log in"))
    await screen.findByText("Could not log in")

    await user.type(password(), "x")

    expect(screen.queryByText("Could not log in")).not.toBeInTheDocument()
  })
})

describe("AuthForm: sign up", () => {
  it("sends JSON, keeps the token in memory, tells the page", async () => {
    fetchMock.mockResolvedValue(json(TOKEN, { status: 201 }))
    const { user, onSignedIn } = renderForm("signup")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "correct-horse")

    await user.click(submit("Create account"))

    await waitFor(() => expect(onSignedIn).toHaveBeenCalledTimes(1))
    const request = fetchMock.mock.calls[0][0] as Request
    expect(new URL(request.url).pathname).toBe("/api/v1/auth/signup")
    expect(await request.json()).toEqual({
      email: "creator@example.com",
      password: "correct-horse",
    })
    expect(getAccessToken()).toBe("tok-123")
  })

  it("409: says under the email field that the account exists, and keeps the password", async () => {
    fetchMock.mockResolvedValue(
      json({ detail: "Email already registered" }, { status: 409 })
    )
    const { user } = renderForm("signup")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "correct-horse")

    await user.click(submit("Create account"))

    expect(
      await screen.findByText(
        "An account with this email already exists. Log in instead."
      )
    ).toBeInTheDocument()
    expect(email()).toHaveAttribute("aria-invalid", "true")
    expect(password()).toHaveValue("correct-horse")
  })

  it("the field message is linked to its field for a screen reader", async () => {
    const { user } = renderForm("signup")
    await user.click(submit("Create account"))

    const message = screen.getByText("Enter your email.")
    expect(email()).toHaveAttribute("aria-describedby", message.id)
    expect(message.id).not.toBe("")
  })
})

describe("AuthForm: focus goes to the first field with a message", () => {
  it("nothing typed: the email field, not the button that was pressed", async () => {
    const { user } = renderForm("login")

    await user.click(submit("Log in"))

    expect(email()).toHaveFocus()
  })

  it("a good email and a 7-character password: the password field", async () => {
    const { user } = renderForm("signup")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "1234567")

    await user.click(submit("Create account"))

    expect(password()).toHaveFocus()
  })

  it("409 (email taken, found by the server): the email field", async () => {
    fetchMock.mockResolvedValue(
      json({ detail: "Email already registered" }, { status: 409 })
    )
    const { user } = renderForm("signup")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "correct-horse")

    await user.click(submit("Create account"))

    await screen.findByText(
      "An account with this email already exists. Log in instead."
    )
    expect(email()).toHaveFocus()
  })

  it("422 about the password (found by the server): the password field", async () => {
    // The shape FastAPI answers with for a rejected field.
    fetchMock.mockResolvedValue(
      json(
        {
          detail: [
            {
              type: "string_too_short",
              loc: ["body", "password"],
              msg: "String should have at least 8 characters",
              input: "correct-horse",
            },
          ],
        },
        { status: 422 }
      )
    )
    const { user } = renderForm("signup")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "correct-horse")

    await user.click(submit("Create account"))

    await screen.findByText("Use a password of 8 to 128 characters.")
    expect(password()).toHaveFocus()
  })

  it("a wrong login (an alert, no field to point at): focus stays where the Creator pressed", async () => {
    fetchMock.mockResolvedValue(
      json({ detail: "Incorrect email or password" }, { status: 401 })
    )
    const { user } = renderForm("login")
    await user.type(email(), "creator@example.com")
    await user.type(password(), "wrong-password")

    await user.click(submit("Log in"))

    await screen.findByRole("alert")
    expect(email()).not.toHaveFocus()
    expect(password()).not.toHaveFocus()
  })
})
