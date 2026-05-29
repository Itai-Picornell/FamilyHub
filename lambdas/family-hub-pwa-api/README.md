# family-hub-pwa-api

REST API for the Vue PWA. **Planned — not implemented yet** (currently a stub
returning 501). See the [root README](../../README.md) for the full picture.

## Planned configuration

| Setting | Value |
|---------|-------|
| Runtime / Arch | Python 3.13 / arm64 |
| Handler | `lambda_function.lambda_handler` |
| Trigger | API Gateway HTTP API with a **Cognito JWT authorizer** |
| Memory / Timeout | 512 MB / 10 s |

Will expose CRUD endpoints (`/expenses`, `/events`, `/shopping`, `/notes`,
`/dashboard`) over the same DynamoDB tables the Slack bot uses, secured per user.

## Deploy

```bash
zip lambda.zip lambda_function.py
```
