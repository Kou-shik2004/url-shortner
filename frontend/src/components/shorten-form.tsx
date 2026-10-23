import { WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { strings } from "@/strings"

export type FormAlert = { title: string; message: string }

type ShortenFormProps = {
  value: string
  onValueChange: (value: string) => void
  onSubmit: () => void
  pending: boolean
  // Problem with the pasted URL itself (API 422, or empty). Shown under the field.
  fieldError?: string
  // Problem that is not about the field (429, network, server). Shown above the field.
  alert?: FormAlert
}

export function ShortenForm({
  value,
  onValueChange,
  onSubmit,
  pending,
  fieldError,
  alert,
}: ShortenFormProps) {
  return (
    <form
      noValidate
      onSubmit={(event) => {
        event.preventDefault()
        onSubmit()
      }}
    >
      <FieldGroup>
        {alert && (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>{alert.title}</AlertTitle>
            <AlertDescription>{alert.message}</AlertDescription>
          </Alert>
        )}
        <Field data-invalid={fieldError ? true : undefined}>
          <FieldLabel htmlFor="long-url">
            {strings.form.longUrlLabel}
          </FieldLabel>
          <Input
            id="long-url"
            className="font-mono"
            autoFocus
            type="text"
            inputMode="url"
            autoComplete="off"
            spellCheck={false}
            placeholder={strings.form.placeholder}
            value={value}
            onChange={(event) => onValueChange(event.target.value)}
            aria-invalid={fieldError ? true : undefined}
            aria-describedby={fieldError ? "long-url-error" : undefined}
          />
          {fieldError && (
            <FieldError id="long-url-error">{fieldError}</FieldError>
          )}
        </Field>
        <Button type="submit" disabled={pending}>
          {pending && <Spinner aria-hidden="true" data-icon="inline-start" />}
          {pending ? strings.form.submitting : strings.form.submit}
        </Button>
      </FieldGroup>
    </form>
  )
}
