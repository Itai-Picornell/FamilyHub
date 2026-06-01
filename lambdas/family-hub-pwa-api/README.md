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
| Role | `family-hub-pwa-api-role` (Query 4 tables; PutItem events/shopping/notes; DeleteItem 4 tables; UpdateItem shopping) |

## Endpoints

The browser calls the API directly (same JWT), with CORS for the web origin.
Responses use the exact camelCase shape the frontend's TypeScript types expect;
money stays in integer cents.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/dashboard` | Aggregated home: month total, by-category, 6-month trend, **per-category moving-average forecast**, KPIs, upcoming events |
| GET | `/expenses?month=YYYY-MM` | Expenses for a month (defaults to current) |
| GET | `/events` | Upcoming, non-cancelled events (~120 days) |
| GET | `/shopping` | Full shopping list (pending first, then bought) |
| GET | `/notes` | Notes, newest first |
| POST | `/shopping` · `/notes` · `/events` | Quick-add |
| POST | `/shopping/{id}/status` | Toggle bought/pending `{ status }` |
| POST | `/shopping/{id}/delete` · `/notes/{id}/delete` | Delete |
| POST | `/events/{id}/delete?date=` · `/expenses/{id}/delete?date=` | Delete (SK needs the date) |

POST is used for deletes/updates (not DELETE/PATCH) so the existing API Gateway
route + CORS cover them with no extra config. Writes stamp `created_by` from the
Cognito JWT claims (`web:<email|sub>`). Shopping items and events carry a DynamoDB
TTL (30 / 90 days).

## Deploy

```bash
zip lambda.zip lambda_function.py
aws lambda update-function-code \
  --function-name family-hub-pwa-api \
  --zip-file fileb://lambda.zip \
  --profile family-hub --region eu-south-2
```
