# Frontend

React + TypeScript + Vite + Tailwind + shadcn/ui (Base UI, `nova` style, Phosphor icons) + TanStack
Router and Query. How to run it, test it and regenerate the API client: see the root `README.md`
("Frontend"). Design decisions: `DESIGN.md` at the repo root.

To add a shadcn component: `npx shadcn@latest add <name>`. Components are our own code in
`src/components/ui`; change the theme tokens in `src/index.css` first, a component variant second.
