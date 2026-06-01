# Family Hub — Conversational Household Assistant

> Serverless family assistant on AWS. A conversational Slack bot (text, photos and
> — soon — voice) powered by Amazon Bedrock with tool use, plus an installable Vue 3
> PWA.

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Vue.js](https://img.shields.io/badge/Vue.js-3-4FC08D?logo=vue.js&logoColor=white)](https://vuejs.org/)
[![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)](https://vitejs.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-4-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900?logo=amazon-aws&logoColor=white)](https://aws.amazon.com/)
[![Amazon Bedrock](https://img.shields.io/badge/Bedrock-Claude%20Haiku-6B4FBB?logo=anthropic&logoColor=white)](https://aws.amazon.com/bedrock/)
[![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC?logo=terraform&logoColor=white)](https://www.terraform.io/)

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
  - [Bird's-eye view](#birds-eye-view)
  - [Conversational layer (Slack bot)](#conversational-layer-slack-bot)
  - [AI layer](#ai-layer)
  - [Scheduled layer](#scheduled-layer)
  - [Web layer (PWA + hosting)](#web-layer-pwa--hosting)
  - [Data layer](#data-layer)
  - [Secrets & configuration](#secrets--configuration)
- [Security](#security)
- [CI/CD](#cicd)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Cost](#cost)
- [Status & Roadmap](#status--roadmap)

---

## Overview

**Family Hub** centralizes the running of a household — expenses (including a home
renovation), calendar events, shopping list and shared notes — through a single
conversational assistant.

The **primary channel is a Slack bot**: you talk to it in natural Spanish ("compré
pan y leche, 6,50 € en Mercadona", "el martes viene Pedro a las 10", "¿cuánto llevo
gastado este mes?") and it understands intent, extracts structured data and persists
it — no forms, no commands. A complementary **Vue 3 PWA** offers dashboards, charts
and a calendar for visualization on mobile and desktop.

Everything runs **100% serverless on AWS** in `eu-south-2`, with no servers to
maintain, component-level isolation and a target cost under 5 €/month.

### Key features

- Conversational Slack bot with **Amazon Bedrock (Claude Haiku 4.5) + tool use**
- **Multi-turn tool loop**: the model chains tools (find → act) in one conversation
- **Conversation memory** per channel (DynamoDB with TTL auto-expiry)
- **Receipt photos → expense**: Claude vision reads a ticket photo and registers it
- Four domains: **expenses, events, shopping list, notes**
- Automatic **daily reminder** (07:00) and **weekly summary** (Sun 20:00) to Slack
- Installable **Vue 3 PWA** with a premium fintech UI (light/dark, responsive)
- **Least-privilege IAM** (one role per Lambda), encrypted secrets, HMAC-verified webhooks
- **CI/CD via GitHub Actions with OIDC** (no long-lived AWS keys)

---

## Architecture

### Bird's-eye view

Three independent Lambdas, **separated by trigger** (Slack webhook, cron, HTTP API),
each self-contained. Shared persistence in DynamoDB; intelligence in Bedrock.

```mermaid
graph TB
    subgraph "Users"
        SLACK[Family on Slack]
        WEB[Family on the PWA]
    end

    subgraph "Entry"
        APIGW[API Gateway HTTP API]
        APIGW2[API Gateway HTTP API<br/>Cognito JWT authorizer]
        EVB[EventBridge Scheduler]
        CF[CloudFront + Route 53]
        COG[Cognito User Pool]
    end

    subgraph "Compute (AWS Lambda, Python 3.13 arm64)"
        BOT[family-hub-slack-bot]
        SCHED[family-hub-scheduled-tasks]
        PWAAPI[family-hub-pwa-api]
    end

    subgraph "AI"
        BR[Amazon Bedrock<br/>Claude Haiku 4.5 + tool use]
    end

    subgraph "Data (DynamoDB)"
        EXP[(expenses)]
        EVT[(events)]
        SHO[(shopping)]
        NOT[(notes)]
        CONV[(conversations)]
    end

    subgraph "Config"
        SSM[SSM Parameter Store<br/>SecureString + KMS]
    end

    SLACK --> APIGW --> BOT
    BOT --> BR
    BOT --> EXP & EVT & SHO & NOT & CONV
    BOT --> SSM

    EVB --> SCHED
    SCHED --> EXP & EVT
    SCHED --> SLACK

    WEB --> CF
    CF --> S3[(S3 private<br/>PWA bundle)]
    WEB --> COG
    WEB -->|Bearer JWT| APIGW2 --> PWAAPI
    PWAAPI --> EXP & EVT & SHO & NOT

    BOT -.logs.-> CW[CloudWatch Logs]
    SCHED -.logs.-> CW
```

---

### Conversational layer (Slack bot)

`family-hub-slack-bot` is the heart of the project. Slack delivers every DM and
mention to a single webhook, so this Lambda owns **all domains**.

Request flow:

1. API Gateway invokes the Lambda with the Slack event.
2. The request signature is verified with **HMAC-SHA256** (Slack signing secret);
   stale/replayed requests are rejected.
3. Conversation history for that channel is loaded from DynamoDB (text-only, last
   turns, expiring after 1h idle).
4. The message (and any **receipt image**) is sent to **Bedrock** with the catalog
   of tools available.
5. A **multi-turn tool-use loop** runs: when the model requests a tool, the matching
   domain function executes (read/write DynamoDB) and the result is fed back, until
   the model produces a final reply.
6. The reply is posted to Slack (Slack `mrkdwn` formatting); the updated conversation
   is saved.

The code is organized by domain inside the Lambda's own folder (no cross-Lambda
imports). Each domain module exposes `TOOLS` (JSON-Schema definitions) and an
`execute()` dispatcher:

| Module | Domain | Tools |
|--------|--------|-------|
| `expenses.py` | Expenses | register, query (date range + category), delete |
| `events.py` | Calendar | register, query, mark done, delete |
| `shopping.py` | Shopping list | add, list, mark bought, remove |
| `notes.py` | Notes | add, list/search, delete |

Adding a domain = a new module + two lines in `lambda_function.py`.

---

### AI layer

- **Amazon Bedrock — Claude Haiku 4.5**, invoked via the **EU inference profile**
  (`eu.anthropic.claude-haiku-4-5`), keeping data in European regions.
- **Tool use (function calling)**: the model maps free-form Spanish to structured
  tool calls. No regex, no manual parsing.
- **Vision**: receipt photos uploaded to Slack are downloaded and passed to Claude
  as an image block; it extracts amount, vendor, date and category.
- **Voice notes**: audio messages are uploaded to S3 and transcribed with **Amazon
  Transcribe** (batch, `es-ES`); the text then flows through the same tool loop.
- **Cost guards**: bounded tool-loop iterations, capped output tokens, truncated
  input, and a result cap so a huge query never floods the model.
- Model choice is documented in [`docs/ai-stack-decision.md`](docs/ai-stack-decision.md)
  (Haiku over Sonnet/Opus/Lex; Amazon Transcribe over Whisper for voice).

---

### Scheduled layer

`family-hub-scheduled-tasks` is triggered by **EventBridge Scheduler** (not HTTP) and
posts to a Slack channel:

| Job | Schedule (Europe/Madrid) | Action |
|-----|--------------------------|--------|
| `daily_reminder` | Every day 07:00 | Today's pending events (silent if none) |
| `weekly_summary` | Sunday 20:00 | Last 7 days of expenses + next 7 days of events |

Timezone-aware cron auto-adjusts for daylight saving.

---

### Web layer (PWA + hosting)

An installable **Vue 3 + TypeScript PWA** for visualization (private, login-gated by
design). Premium fintech UI: balance card with a trend **sparkline**, **donut chart**
by category, KPIs, calendar agenda, shopping and notes — light/dark theme, responsive
(sidebar on desktop, bottom nav on mobile), reusable component library.

Hosting is provisioned with **Terraform** (`infra/terraform/static-site/`):

- Private **S3** bucket (no public access).
- **CloudFront** distribution with HTTPS (existing ACM wildcard cert) and SPA
  fallback (403/404 → `index.html`).
- **Origin Access Control** so only CloudFront can read the bucket.
- **Route 53** A-alias → `casa.itaipicornell.com`.

CloudFront serves only the static bundle. The PWA is gated by **Amazon Cognito**
(User Pool, SRP, no Hosted UI, no self sign-up): the auth store restores the
session before mount and **calls the `family-hub-pwa-api` HTTP API directly**,
attaching a fresh, auto-refreshed JWT (`Authorization: Bearer`) to every request.
API Gateway validates it with a **Cognito JWT authorizer** and CORS allows the web
origin; the Lambda then reads/writes real data in DynamoDB.

---

### Data layer

**Amazon DynamoDB**, on-demand, one table per domain (single-table pattern within each).
Money is stored in **cents** (integer), never float.

| Table | Keys | TTL |
|-------|------|-----|
| `family-hub-expenses` | `PK=HOUSEHOLD#…`, `SK=EXPENSE#<date>#<id>` + GSI1 by category | — (permanent history) |
| `family-hub-events` | `SK=EVENT#<date>#<id>` | 90 days after the event |
| `family-hub-shopping` | `SK=SHOP#<id>` | 30 days after creation |
| `family-hub-notes` | `SK=NOTE#<id>` | — |
| `family-hub-conversations` | `PK=CONV#<channel>` | 1h idle (bot memory) |

Schema details live in [`docs/infrastructure-setup.md`](docs/infrastructure-setup.md).

---

### Secrets & configuration

- **SSM Parameter Store (SecureString, KMS-encrypted)** for the Slack bot token and
  signing secret (`/family-hub/slack/*`). Chosen over Secrets Manager for cost (free).
- **Lambda environment variables** for non-sensitive config (`HOUSEHOLD_ID`, `LOG_LEVEL`).
- Secrets are read once per container and cached (`@cache`) — no per-invocation cost.

---

## Security

Defense in depth, security-first:

- **Webhook authenticity**: every Slack request verified with HMAC-SHA256 + 5-minute
  replay window. Invalid signatures rejected with 401.
- **Least-privilege IAM**: one execution role per Lambda, scoped to `family-hub-*`
  resources only (the AWS account is shared with other personal projects).
- **Encrypted secrets at rest**: SSM SecureString with KMS; `kms:Decrypt` granted only
  via the SSM service condition.
- **Private storage**: the S3 web bucket is reachable only through CloudFront (OAC).
- **HTTPS everywhere**: CloudFront and API Gateway enforce TLS.
- **No long-lived cloud keys in CI**: GitHub Actions authenticates via OIDC.
- **Bounded LLM usage**: iteration/token caps prevent runaway cost or loops.

---

## CI/CD

**GitHub Actions** with **OpenID Connect (OIDC)** — no AWS access keys stored as secrets.

- `deploy-lambdas.yml` — on push to `main` touching `lambdas/**`, packages each Lambda
  and runs `aws lambda update-function-code`. The assumed role can only update
  `family-hub-*` functions.
- `frontend-ci.yml` — typecheck (`vue-tsc`) + production build on every PR.

The OIDC role trusts only `repo:Itai-Picornell/FamilyHub:ref:refs/heads/main`.

---

## Tech Stack

### Backend (Lambdas)

- **Python 3.13** (arm64 / Graviton) — stdlib + `boto3` only, no external deps by default
- **Amazon Bedrock** (Claude Haiku 4.5) — conversational AI with tool use
- **Ruff** — linting & formatting

### Frontend (PWA)

- **Vue 3** (Composition API, `<script setup>`) + **TypeScript**
- **Vite 8** + **vite-plugin-pwa** (installable, service worker)
- **Pinia** (UI state: theme) · **TanStack Query** (server state — for the API phase)
- **Tailwind CSS 4** (CSS-first config, custom design tokens)
- **lucide-vue-next** (icons) · **Inter** (bundled, no CDN)

### AWS Infrastructure

- **Lambda** · **API Gateway (HTTP API)** · **EventBridge Scheduler**
- **DynamoDB** · **S3** · **CloudFront** · **Route 53** · **ACM**
- **Bedrock** · **SSM Parameter Store** · **KMS** · **CloudWatch Logs** · **IAM**

### Tooling

- **Terraform** (static-site hosting) · **GitHub Actions** (OIDC CI/CD)

---

## Project Structure

```
family-hub/
│
├── lambdas/                         One folder per Lambda, self-contained
│   ├── family-hub-slack-bot/        Conversational bot (all domains)
│   │   ├── lambda_function.py       Handler + Bedrock tool-use loop + dispatcher
│   │   ├── shared.py                Settings, cached AWS clients, SSM secrets
│   │   ├── slack.py                 HMAC verify + outbound messages + mrkdwn
│   │   ├── conversation.py          Per-channel memory (DynamoDB + TTL)
│   │   ├── transcribe.py            Voice notes → Amazon Transcribe (batch)
│   │   ├── expenses.py              Expenses domain (tools + DynamoDB)
│   │   ├── events.py                Events domain
│   │   ├── shopping.py              Shopping list domain
│   │   └── notes.py                 Notes domain
│   ├── family-hub-scheduled-tasks/  Daily reminder + weekly summary (EventBridge)
│   └── family-hub-pwa-api/          REST API for the PWA (Cognito JWT authorizer)
│
├── frontend/                        Vue 3 PWA
│   └── src/
│       ├── components/              BalanceCard, CategoryDonut, Sparkline, AsyncBlock,
│       │                            CategoryIcon, DateChip, StatTile, AppCard,
│       │                            SideNav, BottomNav, FabButton
│       ├── views/                   Dashboard, Expenses, Calendar, Shopping, Notes, Login
│       ├── stores/                  Pinia (theme, auth)
│       ├── lib/                     api, queries (TanStack), cognito, format, categories, nav
│       └── types/                   shared TS types
│
├── infra/terraform/static-site/     S3 + CloudFront + Route 53 (hosting)
├── docs/                            ADRs and manual AWS setup (Spanish)
├── .github/workflows/               OIDC deploy (lambdas) + frontend CI
├── pyproject.toml                   Ruff config (only)
└── CLAUDE.md                        Project source of truth
```

### Deploying a Lambda

`slack-bot` has several modules; `pwa-api`/`scheduled-tasks` are single-file:

```bash
cd lambdas/family-hub-slack-bot && zip lambda.zip *.py
# push to main (CI deploys via OIDC) or upload the zip in the Lambda console
```

### Running the PWA locally

```bash
cd frontend && pnpm install && pnpm dev
```

---

## Cost

Target **< 5 €/month**; current real cost **~2 €/month**, dominated by Bedrock.
Everything else (Lambda, API Gateway, DynamoDB, SSM, KMS, EventBridge, CloudFront,
Route 53 record) sits comfortably within free tiers or costs cents. A monthly AWS
Budget alert guards against surprises.

---

## Status & Roadmap

| Area | Status |
|------|--------|
| Slack bot — expenses, events, shopping, notes | ✅ Live |
| Conversation memory + receipt vision | ✅ Live |
| Scheduled reminders & weekly summary | ✅ Live |
| Static-site hosting (Terraform) | ✅ Live |
| PWA UI + Cognito login | ✅ Live |
| `pwa-api` CRUD (read · add · delete · toggle) via TanStack Query | ✅ Code complete |
| CI/CD (OIDC, lambdas) | ✅ Live |
| Voice notes (Amazon Transcribe, eu-west-1) | ✅ Live |
| Spending predictions (per-category moving average) | ✅ Code complete |
| Spending anomalies | 🔜 Planned |

---

**Author:** Itai Picornell · Region `eu-south-2` · [`CLAUDE.md`](./CLAUDE.md) is the project source of truth.
