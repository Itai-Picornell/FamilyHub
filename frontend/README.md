# Family Hub — PWA

Installable **Vue 3 + TypeScript** PWA for the household. Private, login-gated by
design (the Slack bot is the main input channel; this web is for visualization).

See the [root README](../README.md) for the full architecture.

## Stack

- **Vue 3** (Composition API, `<script setup>`) + **TypeScript**
- **Vite 8** + **vite-plugin-pwa** (installable, service worker)
- **Pinia** — UI state (theme, auth) · **TanStack Query** — server state (API phase)
- **Tailwind CSS 4** — CSS-first design tokens (teal accent, cherry/green semantics)
- **amazon-cognito-identity-js** — SRP auth against the Cognito User Pool
- **lucide-vue-next** icons · **Inter** font (bundled, no CDN)

## Design system

Premium fintech UI, mobile-first, light/dark theme (persisted in Pinia, follows the
OS by default). Reusable components:

| Component | Purpose |
|-----------|---------|
| `BalanceCard` | Dark "bank card" with amount, month-over-month trend and a background sparkline |
| `CategoryDonut` | SVG donut chart of spending by category |
| `Sparkline` | Generic SVG trend line (red up / green down) |
| `CategoryIcon` | Neutral category icon in a tinted circle |
| `DateChip` | Calendar-style day/month block for agenda items |
| `ForecastCard` | Next-month per-category spending forecast (bars) |
| `StatTile` | Small KPI tile |
| `AppCard` | Base surface card |
| `SideNav` / `BottomNav` | Desktop sidebar / mobile bottom navigation |
| `FabButton` | Floating "+" button to add items |
| `BaseModal` | Reusable dialog (bottom-sheet on mobile, centered on desktop) |
| `ToastHost` | Toast notifications (`lib/toast.ts`) |
| `ConfirmDialog` | Promise-based confirm dialog (`lib/confirm.ts`) |
| `AsyncBlock` | Loading / error wrapper for queries |

Views: Dashboard, Expenses, Calendar, Shopping, Notes.

> Data is currently **mock** (`src/data/mock.ts`). It will be replaced by TanStack
> Query calls to `family-hub-pwa-api` once that Lambda is live.

## Authentication

The PWA is gated by **Amazon Cognito** (User Pool, SRP flow — no Hosted UI). There is
no self sign-up: family members are created by an admin in the console and set their
own password on first login (`NEW_PASSWORD_REQUIRED` challenge, handled in `LoginView`).

- `src/lib/cognito.ts` — thin wrapper over `amazon-cognito-identity-js`
  (`signIn`, `completeNewPassword`, `restoreSession`, `getIdToken`, `signOut`).
- `src/stores/auth.ts` — Pinia store; `restore()` runs before mount, `freshIdToken()`
  returns an auto-refreshed JWT for the API's `Authorization` header.
- `src/router` — a `beforeEach` guard redirects unauthenticated users to `/login`.

Config is read from `.env` (`VITE_COGNITO_*`). These IDs are **public by design**
(they ship in the bundle) — they are not secrets. Copy `.env.example` to `.env`.

## PWA & icons (installable on mobile)

The app is an installable PWA (`vite-plugin-pwa`, auto-updating service worker).
The manifest ships maskable icons, an Apple touch icon and a branded favicon, so
both **Android (Chrome → "Install app")** and **iOS (Safari → Share → "Add to Home
Screen")** add it as a standalone app with the house icon.

Icons live in `public/` and are generated from a single source SVG with the
official generator — re-run only if the brand icon changes:

```bash
pnpm dlx @vite-pwa/assets-generator@latest --preset minimal-2023 public/favicon.svg
```

## Commands

```bash
pnpm install      # install dependencies
pnpm dev          # dev server (http://localhost:5173)
pnpm typecheck    # vue-tsc --noEmit
pnpm build        # production build → dist/
pnpm preview      # preview the production build
```

## Deployment

Build output (`dist/`) is uploaded to the private S3 bucket served by CloudFront
(`casa.itaipicornell.com`). Hosting is provisioned with Terraform in
`../infra/terraform/static-site/`.
