import { act, renderHook } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { useCopy } from "./use-copy"

const SHORT_URL = "http://localhost:8000/api/v1/urls/jlcYVYa"

// jsdom has no clipboard; this stands in for the browser API (not for our own code).
let writeText: ReturnType<typeof vi.fn>

beforeEach(() => {
  vi.useFakeTimers()
  writeText = vi.fn().mockResolvedValue(undefined)
  Object.defineProperty(navigator, "clipboard", {
    value: { writeText },
    configurable: true,
  })
})

afterEach(() => {
  vi.useRealTimers()
})

describe("useCopy", () => {
  it("starts as not copied", () => {
    const { result } = renderHook(() => useCopy())

    expect(result.current.copied).toBe(false)
    expect(writeText).not.toHaveBeenCalled()
  })

  it("writes exactly the given text to the clipboard and reports copied", async () => {
    const { result } = renderHook(() => useCopy())

    await act(() => result.current.copy(SHORT_URL))

    expect(writeText).toHaveBeenCalledTimes(1)
    expect(writeText).toHaveBeenCalledWith(SHORT_URL)
    expect(result.current.copied).toBe(true)
  })

  it("stays copied at 1999 ms and is no longer copied at 2000 ms", async () => {
    const { result } = renderHook(() => useCopy())
    await act(() => result.current.copy(SHORT_URL))

    act(() => vi.advanceTimersByTime(1999))
    expect(result.current.copied).toBe(true)

    act(() => vi.advanceTimersByTime(1))
    expect(result.current.copied).toBe(false)
  })

  it("a second copy restarts the 2 seconds", async () => {
    const { result } = renderHook(() => useCopy())
    await act(() => result.current.copy(SHORT_URL))
    act(() => vi.advanceTimersByTime(1500))

    await act(() => result.current.copy(SHORT_URL))
    act(() => vi.advanceTimersByTime(1999))
    expect(result.current.copied).toBe(true)

    act(() => vi.advanceTimersByTime(1))
    expect(result.current.copied).toBe(false)
  })

  it("reset clears copied at once and cancels the timer", async () => {
    const { result } = renderHook(() => useCopy())
    await act(() => result.current.copy(SHORT_URL))

    act(() => result.current.reset())

    expect(result.current.copied).toBe(false)
    expect(vi.getTimerCount()).toBe(0)
  })

  it("when the browser refuses to write: not copied, failed", async () => {
    writeText.mockRejectedValue(
      new DOMException("Document is not focused", "NotAllowedError")
    )
    const { result } = renderHook(() => useCopy())

    await act(() => result.current.copy(SHORT_URL))

    expect(result.current.copied).toBe(false)
    expect(result.current.failed).toBe(true)
    expect(vi.getTimerCount()).toBe(0)
  })

  it("a copy that works after a refusal clears failed", async () => {
    writeText.mockRejectedValueOnce(
      new DOMException("Document is not focused", "NotAllowedError")
    )
    const { result } = renderHook(() => useCopy())
    await act(() => result.current.copy(SHORT_URL))

    await act(() => result.current.copy(SHORT_URL))

    expect(result.current.failed).toBe(false)
    expect(result.current.copied).toBe(true)
  })

  it("a refusal after a copy ends the Copied state at once", async () => {
    const { result } = renderHook(() => useCopy())
    await act(() => result.current.copy(SHORT_URL))
    writeText.mockRejectedValue(
      new DOMException("Document is not focused", "NotAllowedError")
    )

    await act(() => result.current.copy(SHORT_URL))

    expect(result.current.copied).toBe(false)
    expect(result.current.failed).toBe(true)
  })

  it("reset clears failed", async () => {
    writeText.mockRejectedValue(
      new DOMException("Document is not focused", "NotAllowedError")
    )
    const { result } = renderHook(() => useCopy())
    await act(() => result.current.copy(SHORT_URL))

    act(() => result.current.reset())

    expect(result.current.failed).toBe(false)
  })

  it("leaves no timer behind when the component goes away", async () => {
    const { result, unmount } = renderHook(() => useCopy())
    await act(() => result.current.copy(SHORT_URL))

    unmount()

    expect(vi.getTimerCount()).toBe(0)
  })
})
