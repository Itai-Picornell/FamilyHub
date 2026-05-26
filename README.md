# Family Hub

Asistente familiar serverless en AWS: bot conversacional en Slack (texto + voz) y
PWA Vue 3 para gestionar gastos, eventos de obra, listas de la compra, recetas y
notas del hogar.

> **Contexto completo del proyecto:** [`CLAUDE.md`](./CLAUDE.md) — fuente única
> de verdad. Léelo antes de tocar nada.

## Estructura del repo

```
family-hub/
├── backend/        # Python 3.12 + Lambda Powertools, arquitectura hexagonal
│   ├── src/
│   │   ├── domain/         # núcleo puro
│   │   ├── application/    # casos de uso + puertos
│   │   ├── infrastructure/ # adaptadores (DynamoDB, Bedrock, Slack, Whisper…)
│   │   └── handlers/       # entry points de las 3 Lambdas
│   └── tests/      # unit / integration (moto) / e2e
├── frontend/       # Vue 3 + Vite + TS + Pinia + TanStack Query + Tailwind
├── infra/
│   └── terraform/static-site/  # S3 + CloudFront + Route 53 (Fase 4)
├── docs/           # ADRs y setup manual de AWS
└── .github/workflows/          # CI/CD con OIDC
```

## Puesta en marcha — Fase 0

```bash
# Backend
cd backend
uv sync
uv run pytest

# Frontend
cd ../frontend
pnpm install
pnpm dev
```

## Stack resumido

- **AWS:** Lambda, DynamoDB, API Gateway HTTP, Cognito, S3, CloudFront,
  EventBridge Scheduler, Secrets Manager, Bedrock — todo en `eu-south-2`.
- **IA:** Claude Haiku (Bedrock) con tool use + Whisper API (OpenAI) para voz.
- **Dominio:** `casa.itaipicornell.com`.
- **Coste objetivo:** <5€/mes.

## Estado

Fase 0 — scaffolding.
