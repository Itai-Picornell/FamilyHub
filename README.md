# Family Hub — Conversational Household Assistant

> A **100% serverless** family assistant on AWS: a conversational Slack bot (text,
> receipt photos and voice) powered by Amazon Bedrock with tool use, plus an
> installable Vue 3 PWA — all glued together with event-driven, least-privilege cloud
> architecture.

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
  - [Compute — three Lambdas by trigger](#compute--three-lambdas-by-trigger)
  - [Conversational layer (Slack bot)](#conversational-layer-slack-bot)
  - [AI layer](#ai-layer)
  - [Scheduled layer](#scheduled-layer)
  - [Web layer (PWA + API + hosting)](#web-layer-pwa--api--hosting)
  - [Data layer](#data-layer)
  - [Secrets & configuration](#secrets--configuration)
- [Security](#security)
- [CI/CD](#cicd)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Local Development & Deployment](#local-development--deployment)
- [Status](#status)

---

## Overview

**Family Hub** centralizes the running of a household — expenses (including a home
renovation), calendar events, shopping list and shared notes — through a single
conversational assistant.

The **primary channel is a Slack bot**: you talk to it in natural Spanish ("compré
pan y leche, 6,50 € en Mercadona", "el martes viene Pedro a las 10", "¿cuánto llevo
gastado este mes?") and it understands intent, extracts structured data and persists
it — no forms, no commands. A complementary **Vue 3 PWA** offers dashboards, charts,
forecasts and a calendar, with full read/write access to the same data.

Everything runs **serverless on AWS** with no servers to maintain, component-level
isolation and security-first defaults.

### Key features

- Conversational Slack bot with **Amazon Bedrock (Claude Haiku 4.5) + tool use**
- **Multi-turn tool loop**: the model chains tools (find → act) in one conversation
- **Conversation memory** per channel (DynamoDB with TTL auto-expiry)
- **Receipt photos → expense**: Claude vision reads a ticket photo and registers it
- **Voice notes → text**: audio transcribed with Amazon Transcribe, then processed
- Four domains: **expenses, events, shopping list, notes**
- Automatic **daily reminder** and **weekly summary** posted to Slack
- **Per-category spending forecast** (moving average) on the dashboard
- Installable **Vue 3 PWA** with a premium fintech UI (light/dark, responsive)
- **Cognito-authenticated** REST API with full CRUD from the web
- **Least-privilege IAM** (one role per Lambda), encrypted secrets, HMAC-verified webhooks
- **CI/CD via GitHub Actions with OIDC** (no long-lived AWS keys)

---

## Architecture

### Bird's-eye view

Three independent Lambdas, **separated by trigger** (Slack webhook, cron, HTTP API),
each self-contained. Shared persistence in DynamoDB; intelligence in Bedrock. Two
separate API Gateways isolate the two security models (Slack HMAC vs Cognito JWT).

```mermaid
graph TB
    subgraph "Users"
        SLACK[Family on Slack]
        WEB[Family on the PWA]
    end

    subgraph "Entry"
        APIGW[API Gateway<br/>HMAC verified]
        APIGW2[API Gateway<br/>Cognito JWT authorizer]
        EVB[EventBridge Scheduler]
        CF[CloudFront + Route 53 + ACM]
        COG[Cognito User Pool]
    end

    subgraph "Compute (AWS Lambda, Python 3.13 arm64)"
        BOT[slack-bot]
        SCHED[scheduled-tasks]
        PWAAPI[pwa-api]
    end

    subgraph "AI / ML"
        BR[Amazon Bedrock<br/>Claude Haiku 4.5 + tool use]
        TR[Amazon Transcribe<br/>voice → text · eu-west-1]
    end

    subgraph "Data (DynamoDB)"
        DB[(expenses · events · shopping<br/>notes · conversations)]
    end

    subgraph "Config"
        SSM[SSM Parameter Store<br/>SecureString + KMS]
    end

    SLACK --> APIGW --> BOT
    BOT --> BR
    BOT --> TR --> S3A[(S3 audio)]
    BOT --> DB
    BOT --> SSM --> KMS[KMS]

    EVB --> SCHED
    SCHED --> DB
    SCHED --> SLACK

    WEB --> CF --> S3W[(S3 private<br/>PWA bundle)]
    WEB --> COG
    WEB -->|Bearer JWT| APIGW2 --> PWAAPI --> DB

    BOT -.logs.-> CW[CloudWatch Logs]
    SCHED -.logs.-> CW
    PWAAPI -.logs.-> CW
```

---

### Compute — three Lambdas by trigger

Each Lambda is a self-contained folder (no cross-Lambda imports — shared 20-line
helpers are duplicated on purpose so every function deploys independently). Runtime:
**Python 3.13 on arm64 / Graviton**, **stdlib + `boto3` only** (no external deps).

| Lambda | Trigger | Responsibility |
|--------|---------|----------------|
| `family-hub-slack-bot` | API Gateway (HMAC) | All conversational domains, Bedrock tool loop, vision, voice transcription, memory |
| `family-hub-scheduled-tasks` | EventBridge Scheduler | Daily reminder + weekly summary to Slack |
| `family-hub-pwa-api` | API Gateway (Cognito JWT) | REST CRUD for the PWA |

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
4. The message (and any **receipt image** or **transcribed voice note**) is sent to
   **Bedrock** with the catalog of tools available.
5. A **multi-turn tool-use loop** runs: when the model requests a tool, the matching
   domain function executes (read/write DynamoDB) and the result is fed back, until
   the model produces a final reply.
6. The reply is posted to Slack (`mrkdwn` formatting); the updated conversation is saved.

The code is organized by domain inside the Lambda's own folder. Each domain module
exposes `TOOLS` (JSON-Schema definitions) and an `execute()` dispatcher:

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
  Transcribe (and its audio bucket) run in **`eu-west-1`** because the service is not
  yet available in the project's primary region.
- **Guardrails**: bounded tool-loop iterations, capped output tokens, truncated input,
  and a result cap so a huge query never floods the model.

---

### Scheduled layer

`family-hub-scheduled-tasks` is triggered by **EventBridge Scheduler** (not HTTP) and
posts to a Slack channel:

| Job | Schedule (Europe/Madrid) | Action |
|-----|--------------------------|--------|
| Daily reminder | Every day 07:00 | Today's pending events (silent if none) |
| Weekly summary | Sunday 20:00 | Last 7 days of expenses + next 7 days of events |

Timezone-aware cron auto-adjusts for daylight saving.

---

### Web layer (PWA + API + hosting)

An installable **Vue 3 + TypeScript PWA**. Premium fintech UI: balance card with a
trend **sparkline**, **donut chart** by category, KPIs, a per-category **forecast**,
calendar agenda, shopping and notes — light/dark theme, responsive (sidebar on
desktop, bottom nav on mobile), with modals, toasts and a reusable component library.
Installable on Android (Chrome) and iOS (Safari → Add to Home Screen).

**Hosting** is provisioned with **Terraform** (`infra/terraform/static-site/`):

- Private **S3** bucket (no public access), read-only by CloudFront via **Origin
  Access Control**.
- **CloudFront** distribution with HTTPS (**ACM** cert) and SPA fallback (403/404 →
  `index.html`).
- **Route 53** A-alias → `casa.itaipicornell.com`.

**Auth & API.** The PWA is gated by **Amazon Cognito** (User Pool, SRP flow, no Hosted
UI, no self sign-up). After login it calls the **`family-hub-pwa-api`** HTTP API
directly, attaching a fresh, auto-refreshed JWT (`Authorization: Bearer`). API Gateway
validates it with a **Cognito JWT authorizer** (CORS scoped to the web origin) before
the Lambda reads/writes DynamoDB. The frontend uses **TanStack Query** for cached
reads and optimistic-invalidation writes.

API surface (all behind the JWT authorizer):

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/dashboard` | Month total, by-category, 6-month trend, per-category forecast, KPIs, upcoming events |
| `GET` | `/expenses` · `/events` · `/shopping` · `/notes` | Domain lists |
| `POST` | `/shopping` · `/notes` · `/events` | Quick-add |
| `POST` | `/{domain}/{id}/delete` | Delete (events/expenses pass the date) |
| `POST` | `/shopping/{id}/status` | Toggle bought / pending |

---

### Data layer

**Amazon DynamoDB**, on-demand, one table per domain (single-table pattern within
each). Money is stored in **cents** (integer), never float.

| Table | Keys | TTL |
|-------|------|-----|
| `family-hub-expenses` | `PK=HOUSEHOLD#…`, `SK=EXPENSE#<date>#<id>` + GSI by category | — (permanent history) |
| `family-hub-events` | `SK=EVENT#<date>#<id>` | 90 days after the event |
| `family-hub-shopping` | `SK=SHOP#<id>` | 30 days after creation |
| `family-hub-notes` | `SK=NOTE#<id>` | — |
| `family-hub-conversations` | `PK=CONV#<channel>` | 1h idle (bot memory) |

---

### Secrets & configuration

- **SSM Parameter Store (SecureString, KMS-encrypted)** for the Slack bot token and
  signing secret (`/family-hub/slack/*`).
- **Lambda environment variables** for non-sensitive config (`HOUSEHOLD_ID`, `LOG_LEVEL`).
- Secrets are read once per container and cached (`@cache`).

---

## Security

Defense in depth, security-first:

- **Webhook authenticity**: every Slack request verified with HMAC-SHA256 + 5-minute
  replay window. Invalid signatures rejected with 401.
- **Authenticated API**: the PWA API sits behind a Cognito JWT authorizer; every
  request carries a short-lived, auto-refreshed token.
- **Least-privilege IAM**: one execution role per Lambda, scoped to `family-hub-*`
  resources only (the AWS account is shared with other personal projects).
- **Encrypted secrets at rest**: SSM SecureString with KMS; `kms:Decrypt` granted only
  via the SSM service condition.
- **Private storage**: the S3 web bucket is reachable only through CloudFront (OAC).
- **HTTPS everywhere**: CloudFront and API Gateway enforce TLS.
- **No long-lived cloud keys in CI**: GitHub Actions authenticates via OIDC.

---

## CI/CD

**GitHub Actions** with **OpenID Connect (OIDC)** — no AWS access keys stored as secrets.

- `deploy-lambdas.yml` — on push to `main` touching `lambdas/**`, packages each Lambda
  and runs `aws lambda update-function-code`. The assumed role can only update
  `family-hub-*` functions.
- `frontend-ci.yml` — typecheck (`vue-tsc`) + production build on every PR; on push to
  `main`, also deploys the build to S3 and invalidates CloudFront.

The OIDC role trusts only the project repository's `main` branch.

---

## Tech Stack

**Backend (Lambdas)** · Python 3.13 (arm64 / Graviton) · stdlib + `boto3` only ·
Amazon Bedrock (Claude Haiku 4.5) · Amazon Transcribe · Ruff (lint & format)

**Frontend (PWA)** · Vue 3 (Composition API, `<script setup>`) + TypeScript · Vite 8
+ vite-plugin-pwa · Pinia (theme, auth) · TanStack Query · Tailwind CSS 4 ·
amazon-cognito-identity-js · lucide-vue-next · Inter (bundled)

**AWS** · Lambda · API Gateway (HTTP API) · EventBridge Scheduler · DynamoDB · S3 ·
CloudFront · Route 53 · ACM · Cognito · Bedrock · Transcribe · SSM Parameter Store ·
KMS · CloudWatch Logs · IAM

**Tooling** · Terraform (static-site hosting) · GitHub Actions (OIDC CI/CD)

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
│   └── family-hub-pwa-api/          REST CRUD API for the PWA (Cognito JWT authorizer)
│
├── frontend/                        Vue 3 PWA
│   └── src/
│       ├── components/              BalanceCard, CategoryDonut, Sparkline, ForecastCard,
│       │                            BaseModal, ToastHost, ConfirmDialog, AsyncBlock,
│       │                            DateChip, StatTile, AppCard, SideNav, BottomNav, FabButton
│       ├── views/                   Dashboard, Expenses, Calendar, Shopping, Notes, Login
│       ├── stores/                  Pinia (theme, auth)
│       ├── lib/                     api, queries (TanStack), cognito, toast, confirm, format
│       └── types/                   shared TS types
│
├── infra/terraform/static-site/     S3 + CloudFront + Route 53 (hosting)
├── .github/workflows/               OIDC deploy (lambdas) + frontend CI/CD
└── pyproject.toml                   Ruff config
```

---

## Local Development & Deployment

```bash
# Run the PWA locally
cd frontend && pnpm install && pnpm dev

# Package a Lambda (push to main deploys it via OIDC)
cd lambdas/family-hub-slack-bot && zip lambda.zip *.py
```

Most AWS infrastructure is created and documented manually in the console (a
deliberate learning choice); only the static-site hosting is managed with Terraform.

---

## Status

| Capability | Status |
|------------|--------|
| Slack bot — expenses, events, shopping, notes | ✅ Live |
| Conversation memory + receipt vision | ✅ Live |
| Voice notes (Amazon Transcribe) | ✅ Live |
| Scheduled reminders & weekly summary | ✅ Live |
| PWA + Cognito login + full CRUD | ✅ Live |
| Per-category spending forecast | ✅ Live |
| Static-site hosting (Terraform) + CI/CD (OIDC) | ✅ Live |
| Spending anomaly detection | 🔜 Planned |

---

**Author:** Itai Picornell · Serverless on AWS (`eu-south-2`, with Transcribe in `eu-west-1`).
