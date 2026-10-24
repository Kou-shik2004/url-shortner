import { WarningCircleIcon } from "@phosphor-icons/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useRef, useState } from "react"

import { sessionQueryOptions } from "@/auth/use-session"
import { startSession, type Session } from "@/auth/session"
import {
  loginApiV1AuthLoginPostMutation,
  signupApiV1AuthSignupPostMutation,
} from "@/client/@tanstack/react-query.gen"
import type { TokenResponse } from "@/client"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { describeAuthError } from "@/lib/auth-error"
import { checkCredentials, type CredentialErrors } from "@/lib/credentials"
import { strings } from "@/strings"

type AuthFormProps = {
  mode: "login" | "signup"
  onSignedIn: () => void
}

export function AuthForm({ mode, onSignedIn }: AuthFormProps) {
  const queryClient = useQueryClient()
  const login = useMutation(loginApiV1AuthLoginPostMutation())
  const signup = useMutation(signupApiV1AuthSignupPostMutation())
  const mutation = mode === "login" ? login : signup
  const text = strings.auth[mode]

  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [errors, setErrors] = useState<CredentialErrors>({})
  const emailInput = useRef<HTMLInputElement>(null)
  const passwordInput = useRef<HTMLInputElement>(null)

  const problem = mutation.isError
    ? describeAuthError(mutation.error)
    : undefined
  const serverField = (field: "email" | "password") =>
    problem?.kind === "field" && problem.field === field
      ? problem.message
      : undefined
  const emailError = errors.email ?? serverField("email")
  const passwordError = errors.password ?? serverField("password")

  function signedIn(data: TokenResponse, address: string) {
    startSession(data.access_token)
    // The server keeps emails in lowercase, so /me would answer the same.
    const session: Session = { email: address.toLowerCase() }
    queryClient.setQueryData(sessionQueryOptions.queryKey, session)
    onSignedIn()
  }

  // The pressed button holds the focus; a message the Creator cannot see from there is easy to miss.
  function focusField(field: "email" | "password") {
    ;(field === "email" ? emailInput : passwordInput).current?.focus()
  }

  function submit() {
    const found = checkCredentials(mode, email, password)
    setErrors(found)
    if (found.email || found.password) {
      focusField(found.email ? "email" : "password")
      return
    }
    // An <input type="email"> already removes spaces around what was pasted.
    const address = email
    const onSuccess = (data: TokenResponse) => signedIn(data, address)
    const onError = (error: unknown) => {
      const found = describeAuthError(error)
      if (found.kind === "field") focusField(found.field)
    }
    if (mode === "login")
      login.mutate(
        { body: { username: address, password } },
        { onSuccess, onError }
      )
    else
      signup.mutate(
        { body: { email: address, password } },
        { onSuccess, onError }
      )
  }

  // A message belongs to what was typed; editing starts a new attempt.
  function edit(field: "email" | "password", value: string) {
    if (field === "email") setEmail(value)
    else setPassword(value)
    setErrors((current) => ({ ...current, [field]: undefined }))
    if (mutation.isError) mutation.reset()
  }

  return (
    <form
      noValidate
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      <FieldGroup>
        {problem?.kind === "alert" && (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>{problem.title}</AlertTitle>
            <AlertDescription>{problem.message}</AlertDescription>
          </Alert>
        )}
        <Field data-invalid={emailError ? true : undefined}>
          <FieldLabel htmlFor="auth-email">
            {strings.auth.emailLabel}
          </FieldLabel>
          <Input
            id="auth-email"
            type="email"
            autoComplete="email"
            autoFocus
            ref={emailInput}
            placeholder={strings.auth.emailPlaceholder}
            value={email}
            onChange={(event) => edit("email", event.target.value)}
            aria-invalid={emailError ? true : undefined}
            aria-describedby={emailError ? "auth-email-error" : undefined}
          />
          {emailError && (
            <FieldError id="auth-email-error">{emailError}</FieldError>
          )}
        </Field>
        <Field data-invalid={passwordError ? true : undefined}>
          <FieldLabel htmlFor="auth-password">
            {strings.auth.passwordLabel}
          </FieldLabel>
          <Input
            id="auth-password"
            type="password"
            ref={passwordInput}
            autoComplete={
              mode === "login" ? "current-password" : "new-password"
            }
            value={password}
            onChange={(event) => edit("password", event.target.value)}
            aria-invalid={passwordError ? true : undefined}
            aria-describedby={
              [
                mode === "signup" ? "auth-password-hint" : null,
                passwordError ? "auth-password-error" : null,
              ]
                .filter(Boolean)
                .join(" ") || undefined
            }
          />
          {mode === "signup" && (
            <FieldDescription id="auth-password-hint">
              {strings.auth.passwordHint}
            </FieldDescription>
          )}
          {passwordError && (
            <FieldError id="auth-password-error">{passwordError}</FieldError>
          )}
        </Field>
        <Button type="submit" disabled={mutation.isPending}>
          {mutation.isPending && (
            <Spinner aria-hidden="true" data-icon="inline-start" />
          )}
          {mutation.isPending ? text.submitting : text.submit}
        </Button>
      </FieldGroup>
    </form>
  )
}
