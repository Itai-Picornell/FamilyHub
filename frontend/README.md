# Family Hub — PWA

Installable **Vue 3 + TypeScript** PWA for the household. Private, login-gated by
design (the Slack bot is the main input channel; this web is for visualization).

See the [root README](../README.md) for the full architecture.

## Stack

- **Vue 3** (Composition API, `<script setup>`) + **TypeScript**
- **Vite 8** + **vite-plugin-pwa** (installable, service worker)
- **Pinia** — UI state (theme) · **TanStack Query** — server state (API phase)
- **Tailwind CSS 4** — CSS-first design tokens (teal accent, cherry/green semantics)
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
| `StatTile` | Small KPI tile |
| `AppCard` | Base surface card |
| `SideNav` / `BottomNav` | Desktop sidebar / mobile bottom navigation |
| `FabButton` | Floating "+" button to add items |

Views: Dashboard, Expenses, Calendar, Shopping, Notes.

> Data is currently **mock** (`src/data/mock.ts`). It will be replaced by TanStack
> Query calls to `family-hub-pwa-api` once that Lambda is live.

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
