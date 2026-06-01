# family-hub-slack-bot

Conversational Slack bot. Receives webhooks via API Gateway HTTP API and talks to
Claude (Bedrock) with tool use + per-channel memory. Handles **all domains** (Slack
delivers everything to one webhook). See the [root README](../../README.md) for the
full picture.

## Code layout

Multiple modules, all packaged in the same zip (no cross-Lambda imports):

| File | Responsibility |
|------|----------------|
| `lambda_function.py` | Entry point: handler, Bedrock tool-use loop, dispatcher, system prompt |
| `shared.py` | Constants, cached AWS clients, SSM secrets |
| `slack.py` | HMAC verification, outbound messages, file download, mrkdwn |
| `conversation.py` | Per-channel memory (DynamoDB + 1h TTL) |
| `transcribe.py` | Voice notes → Amazon Transcribe (batch, `es-ES`, boto3 only) |
| `expenses.py` | Expenses domain (tools + DynamoDB) |
| `events.py` | Events domain |
| `shopping.py` | Shopping list domain |
| `notes.py` | Notes domain |

Each domain exposes `TOOLS` (JSON Schemas) and `execute()`. Add a domain = new module
+ two lines in `lambda_function.py`.

## AWS configuration

| Setting | Value |
|---------|-------|
| Runtime / Arch | Python 3.13 / arm64 |
| Handler | `lambda_function.lambda_handler` |
| Memory / Timeout | 512 MB / **120 s** (voice transcription waits up to ~75 s) |
| Execution role | `family-hub-slack-bot-role` (DynamoDB, Bedrock, SSM, KMS, **S3 + Transcribe** for voice) |
| Trigger | API Gateway HTTP API (`POST /slack/events`) |
| Env vars | `HOUSEHOLD_ID`, `LOG_LEVEL` |

**Slack scopes:** `chat:write`, `im:history`, `im:read`, `im:write`,
`app_mentions:read`, `files:read` (receipt photos + voice notes).

## DynamoDB tables used

`family-hub-expenses`, `family-hub-events`, `family-hub-shopping`,
`family-hub-notes`, `family-hub-conversations`.

## Voice notes

Audio messages are uploaded to the `family-hub-uploads` S3 bucket and transcribed
with **Amazon Transcribe** (batch, `es-ES`) — boto3 only, no external API key. The
recognized text then flows through the normal tool loop. Transcribe's free tier
(60 min/month, first 12 months) covers light use.

## Deploy

```bash
zip lambda.zip *.py
# CI (push to main) deploys via OIDC, or upload the zip in the Lambda console.
```

Only stdlib + boto3 (preinstalled in Lambda) — no external dependencies bundled.
