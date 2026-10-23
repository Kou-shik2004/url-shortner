import { useCallback, useEffect, useRef, useState } from "react"

// Long enough to read "Copied", short enough that the button is ready to copy again.
const COPIED_MS = 2000

export function useCopy() {
  const [copied, setCopied] = useState(false)
  // The browser can refuse the write (no permission, a page that is not secure, no focus).
  const [failed, setFailed] = useState(false)
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined)

  const reset = useCallback(() => {
    clearTimeout(timer.current)
    setCopied(false)
    setFailed(false)
  }, [])

  const copy = useCallback(async (text: string) => {
    clearTimeout(timer.current)
    try {
      await navigator.clipboard.writeText(text)
    } catch {
      setCopied(false)
      setFailed(true)
      return
    }
    setFailed(false)
    setCopied(true)
    timer.current = setTimeout(() => setCopied(false), COPIED_MS)
  }, [])

  useEffect(() => () => clearTimeout(timer.current), [])

  return { copied, failed, copy, reset }
}
