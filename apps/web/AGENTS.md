## Overview

This was frontend application for Sigap-TB built using SvelteKit (Svelte 5).

## Runtime and Dependency Management

- Use Bun, `bun.lock`, and the `apps/web/` working directory; `.npmrc` enables `engine-strict`.
- Install dependencies with `bun install --frozen-lockfile`.
- Start development with `bun run dev`; build with `bun run build` and preview with `bun run preview`.

## Terms

### Validation Commands

- `bun run check` runs Svelte sync and `svelte-check`.
- `bun run lint` runs Prettier check followed by ESLint; `bun run format` applies Prettier.
- `bun run test` runs Vitest once; `bun run test:unit` starts Vitest in its default mode.

### Layout and conventions:

- SvelteKit routes and layouts live in `src/routes/`; shared code/assets live in `src/lib/`.
- TypeScript is strict; Vite config forces Svelte runes mode outside `node_modules`.
- Tests use Vitest client/server projects: Svelte component tests run in headless Chromium and other tests run in Node.
- Prettier uses tabs, single quotes, no trailing commas, and a 100-character print width; Tailwind class sorting is enabled.

### Container/config gotchas:

- Docker installs with `bun install --frozen-lockfile`, builds the SvelteKit Bun adapter output, and serves on port `3000`.
- `API_URL` is supplied by Compose as `http://api:8000`; do not replace the container URL with localhost for service-to-service calls.
