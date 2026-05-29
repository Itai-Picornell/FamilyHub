# family-hub-scheduled-tasks

Triggered by **EventBridge Scheduler** (no HTTP). Posts reminders and summaries to a
Slack channel. See the [root README](../../README.md) for the full picture.

## Jobs

| Job | Schedule (Europe/Madrid) | Action |
|-----|--------------------------|--------|
| `daily_reminder` | Every day 07:00 | Today's pending events → channel (silent if none) |
| `weekly_summary` | Sunday 20:00 | Last 7 days of expenses + next 7 days of events → channel |

Each schedule invokes the Lambda with `{"job": "<name>"}`; the handler dispatches on it.

## AWS configuration

| Setting | Value |
|---------|-------|
| Runtime / Arch | Python 3.13 / arm64 |
| Handler | `lambda_function.lambda_handler` |
| Memory / Timeout | 256 MB / 30 s |
| Execution role | `family-hub-scheduled-tasks-role` (read-only DynamoDB + SSM + KMS + Logs) |

### Environment variables

| Key | Value |
|-----|-------|
| `HOUSEHOLD_ID` | `default` |
| `LOG_LEVEL` | `INFO` |
| `SLACK_CHANNEL_ID` | Destination channel ID (`C0…`) |

### EventBridge schedules (group `family-hub`)

| Name | Cron | Timezone | Payload |
|------|------|----------|---------|
| `family-hub-daily-reminder` | `cron(0 7 * * ? *)` | Europe/Madrid | `{"job": "daily_reminder"}` |
| `family-hub-weekly-summary` | `cron(0 20 ? * SUN *)` | Europe/Madrid | `{"job": "weekly_summary"}` |

## DynamoDB (read-only)

`family-hub-expenses`, `family-hub-events`.

## Deploy

```bash
zip lambda.zip lambda_function.py
```

Single file, stdlib + boto3 only.
