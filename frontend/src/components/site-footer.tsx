import { strings } from "@/strings"

export function SiteFooter() {
  return (
    <footer className="border-t">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6 text-sm text-muted-foreground">
        <span className="font-semibold text-foreground">{strings.appName}</span>
      </div>
    </footer>
  )
}
