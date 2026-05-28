"""
Family Hub - Scheduled Tasks Lambda.

Triggered by EventBridge Scheduler (not a webhook). Each schedule passes a
{"job": "..."} payload and we dispatch on it:

- daily_reminder  (every day 07:00 Europe/Madrid): today's events → Slack channel.
                  Sends nothing if there are no events (avoid daily spam).
- weekly_summary  (Sunday 20:00 Europe/Madrid): last 7 days of expenses + next 7
                  days of events → Slack channel.

Self-contained (Gienco style): duplicates the small SSM/Slack/DynamoDB helpers
rather than sharing code with the slack-bot Lambda.

Handler: lambda_function.lambda_handler
Runtime: Python 3.13 (arm64)
"""

import json
import logging
import os
import urllib.request
from datetime import date, timedelta
from functools import cache
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

# --- Config ------------------------------------------------------------------

AWS_REGION = os.environ.get("AWS_REGION", "eu-south-2")
HOUSEHOLD_ID = os.environ.get("HOUSEHOLD_ID", "default")
HOUSEHOLD_PK = f"HOUSEHOLD#{HOUSEHOLD_ID}"
SLACK_CHANNEL_ID = os.environ["SLACK_CHANNEL_ID"]  # destination channel

EXPENSES_TABLE = "family-hub-expenses"
EVENTS_TABLE = "family-hub-events"

SSM_BOT_TOKEN = "/family-hub/slack/bot-token"
SLACK_CHAT_POST_URL = "https://slack.com/api/chat.postMessage"
SLACK_HTTP_TIMEOUT_SECONDS = 5

EVENT_TYPE_LABELS = {
    "obra": "Obra",
    "cita": "Cita",
    "cumpleanos": "Cumpleaños",
    "recordatorio": "Recordatorio",
    "personal": "Personal",
    "otros": "Otros",
}


# --- AWS clients + secrets ---------------------------------------------------


@cache
def _ssm() -> Any:
    return boto3.client("ssm", region_name=AWS_REGION)


@cache
def _table(name: str) -> Any:
    return boto3.resource("dynamodb", region_name=AWS_REGION).Table(name)


@cache
def _bot_token() -> str:
    resp = _ssm().get_parameter(Name=SSM_BOT_TOKEN, WithDecryption=True)
    return str(resp["Parameter"]["Value"])


# --- Slack outbound ----------------------------------------------------------


def send_to_channel(text: str) -> None:
    payload = json.dumps({"channel": SLACK_CHANNEL_ID, "text": text}).encode()
    request = urllib.request.Request(
        SLACK_CHAT_POST_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {_bot_token()}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    with urllib.request.urlopen(request, timeout=SLACK_HTTP_TIMEOUT_SECONDS) as response:  # noqa: S310
        result = json.loads(response.read())
    if not result.get("ok"):
        logger.error("Slack chat.postMessage failed: %s", result)


# --- DynamoDB reads ----------------------------------------------------------


def query_events(start_iso: str, end_iso: str) -> list[dict[str, Any]]:
    resp = _table(EVENTS_TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK)
        & Key("SK").between(f"EVENT#{start_iso}", f"EVENT#{end_iso}~"),
    )
    items: list[dict[str, Any]] = resp.get("Items", [])
    return [i for i in items if i.get("status") == "pending"]


def query_expenses(start_iso: str, end_iso: str) -> list[dict[str, Any]]:
    resp = _table(EXPENSES_TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK)
        & Key("SK").between(f"EXPENSE#{start_iso}", f"EXPENSE#{end_iso}~"),
    )
    return list(resp.get("Items", []))


# --- Formatting (Slack mrkdwn) -----------------------------------------------


def _fmt_event(e: dict[str, Any]) -> str:
    label = EVENT_TYPE_LABELS.get(e.get("event_type", ""), "Evento")
    time_str = f"{e['event_time']} · " if e.get("event_time") else ""
    line = f"• {time_str}*{e['title']}* _{label}_"
    if e.get("location"):
        line += f" ({e['location']})"
    return line


def _euros(cents: Any) -> float:
    return float(cents) / 100


# --- Jobs --------------------------------------------------------------------


def daily_reminder() -> None:
    """Send today's pending events. Silent if there are none."""
    today = date.today().isoformat()
    events = query_events(today, today)
    if not events:
        logger.info("daily_reminder: no events today, sending nothing")
        return

    events.sort(key=lambda e: e.get("event_time", "99:99"))
    lines = [f":sunny: *Hoy tenéis {len(events)} cosa(s) en el calendario:*", ""]
    lines += [_fmt_event(e) for e in events]
    send_to_channel("\n".join(lines))


def weekly_summary() -> None:
    """Send last 7 days of expenses + next 7 days of events."""
    today = date.today()
    week_ago = (today - timedelta(days=6)).isoformat()
    next_week = (today + timedelta(days=7)).isoformat()
    today_iso = today.isoformat()

    expenses = query_expenses(week_ago, today_iso)
    total = sum(_euros(e["amount_cents"]) for e in expenses)
    by_cat: dict[str, float] = {}
    for e in expenses:
        by_cat[e["category"]] = by_cat.get(e["category"], 0.0) + _euros(e["amount_cents"])

    upcoming = query_events(today_iso, next_week)
    upcoming.sort(key=lambda e: (e.get("event_date", ""), e.get("event_time", "")))

    lines = [":calendar: *Resumen semanal de Bot Casa*", ""]

    lines.append(f"*Gastos de los últimos 7 días:* {total:.2f}€ en {len(expenses)} gasto(s)")
    if by_cat:
        for cat, amount in sorted(by_cat.items(), key=lambda x: -x[1]):
            lines.append(f"  • {cat}: {amount:.2f}€")
    lines.append("")

    if upcoming:
        lines.append(f"*Próximos 7 días:* {len(upcoming)} evento(s)")
        for e in upcoming:
            lines.append(f"  • {e['event_date']} — {_fmt_event(e)[2:]}")
    else:
        lines.append("*Próximos 7 días:* nada en el calendario")

    send_to_channel("\n".join(lines))


# --- Lambda handler ----------------------------------------------------------


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    """Dispatch on event['job'] coming from EventBridge Scheduler."""
    job = event.get("job", "unknown")
    logger.info("scheduled-tasks invoked: job=%s", job)

    try:
        if job == "daily_reminder":
            daily_reminder()
        elif job == "weekly_summary":
            weekly_summary()
        else:
            logger.warning("Unknown job: %s", job)
            return {"statusCode": 400, "body": f"unknown job {job}"}
    except Exception:
        logger.exception("Job %s failed", job)
        return {"statusCode": 500, "body": "job failed"}

    return {"statusCode": 200, "body": "ok"}
