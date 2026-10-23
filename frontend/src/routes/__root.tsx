import { createRootRoute, Link, Outlet } from "@tanstack/react-router"

import { strings } from "@/strings"

export const Route = createRootRoute({
  component: () => (
    <div className="flex min-h-svh flex-col">
      <header className="border-b">
        <div className="mx-auto flex h-12 max-w-6xl items-center px-6">
          <Link to="/" className="text-base font-bold tracking-tight">
            {strings.appName}
          </Link>
        </div>
      </header>
      <Outlet />
    </div>
  ),
})
