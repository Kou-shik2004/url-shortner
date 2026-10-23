import { strings } from "@/strings"

export type CredentialErrors = { email?: string; password?: string }

// The API's own rules (backend schemas/auth.py): a password of 8 to 128 characters. Checked here
// as well, because sign-up allows 3 requests a minute and a rejected request counts as one.
const PASSWORD_MIN = 8
const PASSWORD_MAX = 128

export function checkCredentials(
  mode: "login" | "signup",
  email: string,
  password: string
): CredentialErrors {
  const errors: CredentialErrors = {}
  const text = strings.auth.fieldErrors

  if (email === "") errors.email = text.emailEmpty
  else if (!email.includes("@")) errors.email = text.emailInvalid

  if (mode === "login") {
    if (password === "") errors.password = text.passwordEmpty
  } else {
    // Characters, as the server counts them; `.length` counts UTF-16 units (an emoji is two).
    const length = Array.from(password).length
    if (length < PASSWORD_MIN || length > PASSWORD_MAX)
      errors.password = text.passwordRule
  }
  return errors
}
