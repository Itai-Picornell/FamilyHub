# family-hub-pwa-api

Read/write API for the Vue PWA. Self-contained single-file Lambda (Gienco style).
Fronted by an API Gateway HTTP API with a **Cognito JWT authorizer**, so every
request is already authenticated before it reaches the handler. See the
[root README](../../README.md) for the full picture.

## Configuration

| Setting | Value |
|---------|-------|
| Runtime / Arch | Python 3.13 / arm64 |
| Handler | `lambda_function.lambda_handler` |
| Trigger | API Gateway HTTP API (`GET`/`POST /{proxy+}`) + Cognito JWT authorizer |
| Memory / Timeout | 128 MB / 10 s |
| Env vars | `HOUSEHOLD_ID=default`, `LOG_LEVEL=INFO` |
| Role | `family-hub-pwa-api-role` (Query on 4 tables; PutItem on events/shopping/notes) |

## Endpoints

Responses use the exact camelCase shape the frontend's TypeScript types expect;
money stays in integer cents. The handler tolerates an optional `/api` prefix
(it sits behind a CloudFront `/api/*` behavior).

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/dashboard` | Aggregated home screen: month total, by-category, 6-month trend, moving-average prediction, KPIs, upcoming events |
| GET | `/expenses?month=YYYY-MM` | Expenses for a month (defaults to current) |
| GET | `/events` | Upcoming, non-cancelled events (~120 days) |
| GET | `/shopping` | Full shopping list (pending first, then bought) |
| GET | `/notes` | Notes, newest first |
| POST | `/shopping` | Quick-add `{ item, quantity? }` |
| POST | `/notes` | Quick-add `{ content, title? }` |
| POST | `/events` | Quick-add `{ title, eventDate, eventType?, eventTime?, location? }` |

Writes stamp `created_by` from the Cognito JWT claims (`web:<email|sub>`) for an
audit trail. Shopping items and events carry a DynamoDB TTL (30 / 90 days).

## Deploy

```bash
zip lambda.zip lambda_function.py
aws lambda update-function-code \
  --function-name family-hub-pwa-api \
  --zip-file fileb://lambda.zip \
  --profile family-hub --region eu-south-2
```
