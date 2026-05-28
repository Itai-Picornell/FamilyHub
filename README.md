# Family Hub

Asistente familiar serverless en AWS: bot conversacional en Slack (texto + voz) y
PWA Vue 3 para gestionar gastos, eventos de obra, listas de la compra, recetas y
notas del hogar.

> **Contexto completo del proyecto:** [`CLAUDE.md`](./CLAUDE.md) — fuente única de verdad.

## Estructura del repo

```
family-hub/
├── pyproject.toml         # solo config de ruff (linter Python)
├── lambdas/               # una carpeta por Lambda, un único lambda_function.py dentro
│   ├── family-hub-slack-bot/
│   ├── family-hub-pwa-api/
│   └── family-hub-scheduled-tasks/
├── frontend/              # Vue 3 + Vite + TS + Pinia + TanStack Query + Tailwind v4
├── infra/
│   └── terraform/static-site/   # S3 + CloudFront + Route 53 (Fase 4)
├── docs/                  # ADRs y setup manual de AWS
└── .github/workflows/     # CI del frontend (typecheck + build)
```

## Despliegue de una Lambda

Estilo manual, como en proyectos pequeños y conocidos:

```bash
cd lambdas/family-hub-slack-bot
zip lambda.zip lambda_function.py
# Subir lambda.zip en la consola Lambda → Upload from .zip file
```

No hay CI/CD del backend. Cada Lambda es un fichero, un zip, un upload.

## Stack resumido

- **AWS:** Lambda, DynamoDB, API Gateway HTTP, Function URL, Cognito, S3, CloudFront,
  EventBridge Scheduler, SSM Parameter Store, Bedrock — todo en `eu-south-2`.
- **IA:** Claude Haiku (Bedrock) con tool use + Whisper API (OpenAI) para voz.
- **Dominio:** `casa.itaipicornell.com`.
- **Coste objetivo:** <5€/mes.

## Estado

Fase 2 — primera Lambda (slack-bot echo).
