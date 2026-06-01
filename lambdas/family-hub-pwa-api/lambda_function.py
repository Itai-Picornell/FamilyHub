"""
Family Hub - PWA API Lambda.

Read API consumed by the Vue PWA. Fronted by an API Gateway HTTP API with a
Cognito JWT authorizer, so every request reaching this handler is already
authenticated (the authorizer rejects missing/invalid tokens before invoke).

Self-contained (Gienco style): no imports from other Lambdas. Money stays in
integer cents end to end. Responses use the camelCase shape the frontend's
TypeScript types already expect, so the PWA swaps mock data for fetch() with
no model changes.

Routes:
  GET  /dashboard   aggregated home screen (totals, categories, trend, prediction)
  GET  /expenses    expenses for a month (?month=YYYY-MM, defaults to current)
  GET  /events      upcoming, non-cancelled events
  GET  /shopping    full shopping list (pending + bought)
  GET  /notes       notes, newest first
  POST /shopping    quick-add a shopping item   {item, quantity?}
  POST /notes       quick-add a note            {content, title?}
  POST /events      quick-add an event          {title, eventDate, eventType?, eventTime?, location?}
  POST /shopping/{id}/status   {status: pending|bought}   toggle bought
  POST /shopping/{id}/delete   remove a shopping item
  POST /notes/{id}/delete      remove a note
  POST /events/{id}/delete?date=YYYY-MM-DD     remove an event
  POST /expenses/{id}/delete?date=YYYY-MM-DD   remove an expense

POST is used for deletes/updates (not DELETE/PATCH) so the existing API Gateway
route + CORS cover them with no extra config. Writes stamp created_by from the
Cognito JWT claims (audit trail).

Handler: lambda_function.lambda_handler
Runtime: Python 3.13 (arm64)
"""

import calendar
import json
import logging
import os
import time
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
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

EXPENSES_TABLE = "family-hub-expenses"
EVENTS_TABLE = "family-hub-events"
SHOPPING_TABLE = "family-hub-shopping"
NOTES_TABLE = "family-hub-notes"

TREND_MONTHS = 6  # months shown in the balance sparkline
SHOPPING_TTL_SECONDS = 30 * 24 * 60 * 60  # shopping items auto-archive after 30d
EVENT_TTL_DAYS = 90  # events auto-archive 90d after their date

EVENT_TYPES = {"obra", "cita", "cumpleanos", "recordatorio", "personal", "otros"}

SPANISH_MONTHS = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]


# --- AWS clients (cached per container) --------------------------------------


@cache
def table(name: str) -> Any:
    return boto3.resource("dynamodb", region_name=AWS_REGION).Table(name)


# --- Date helpers ------------------------------------------------------------


def today() -> date:
    """Current date in the household's timezone (Europe/Madrid), UTC fallback."""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Europe/Madrid")).date()
    except Exception:  # noqa: BLE001 - tz db missing: degrade gracefully
        return datetime.now(UTC).date()


def add_months(year: int, month: int, delta: int) -> tuple[int, int]:
    idx = year * 12 + (month - 1) + delta
    return idx // 12, idx % 12 + 1


def month_bounds(year: int, month: int) -> tuple[str, str]:
    """Inclusive ISO date bounds (first..last day) for a given month."""
    last = calendar.monthrange(year, month)[1]
    return f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{last:02d}"


def month_label(year: int, month: int) -> str:
    return f"{SPANISH_MONTHS[month - 1].capitalize()} {year}"


# --- DynamoDB conversions ----------------------------------------------------


def to_int(value: Any) -> int:
    """DynamoDB Number arrives as Decimal; coerce cents to int."""
    return int(value) if isinstance(value, Decimal) else int(value or 0)


def expense_out(item: dict[str, Any]) -> dict[str, Any]:
    out = {
        "id": item["id"],
        "amountCents": to_int(item.get("amount_cents")),
        "category": item.get("category", "otros"),
        "vendor": item.get("vendor", ""),
        "expenseDate": item.get("expense_date", ""),
    }
    if item.get("description"):
        out["description"] = item["description"]
    return out


def event_out(item: dict[str, Any]) -> dict[str, Any]:
    out = {
        "id": item["id"],
        "title": item.get("title", ""),
        "eventDate": item.get("event_date", ""),
        "eventType": item.get("event_type", "otros"),
    }
    if item.get("event_time"):
        out["eventTime"] = item["event_time"]
    if item.get("location"):
        out["location"] = item["location"]
    return out


def shopping_out(item: dict[str, Any]) -> dict[str, Any]:
    out = {
        "id": item["id"],
        "item": item.get("item", ""),
        "status": item.get("status", "pending"),
    }
    if item.get("quantity"):
        out["quantity"] = item["quantity"]
    return out


def note_out(item: dict[str, Any]) -> dict[str, Any]:
    out = {
        "id": item["id"],
        "content": item.get("content", ""),
        "createdAt": item.get("created_at", ""),
    }
    if item.get("title"):
        out["title"] = item["title"]
    return out


# --- DynamoDB queries --------------------------------------------------------


def query_expenses(start_iso: str, end_iso: str) -> list[dict[str, Any]]:
    resp = table(EXPENSES_TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK)
        & Key("SK").between(f"EXPENSE#{start_iso}", f"EXPENSE#{end_iso}~"),
    )
    return resp.get("Items", [])


def query_events(start_iso: str, end_iso: str) -> list[dict[str, Any]]:
    resp = table(EVENTS_TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK)
        & Key("SK").between(f"EVENT#{start_iso}", f"EVENT#{end_iso}~"),
    )
    return resp.get("Items", [])


def query_prefix(table_name: str, prefix: str) -> list[dict[str, Any]]:
    resp = table(table_name).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK) & Key("SK").begins_with(prefix),
    )
    return resp.get("Items", [])


# --- Route handlers ----------------------------------------------------------


def get_dashboard() -> dict[str, Any]:
    now = today()
    cur_y, cur_m = now.year, now.month
    prev_y, prev_m = add_months(cur_y, cur_m, -1)
    next_y, next_m = add_months(cur_y, cur_m, 1)

    # One query covering the whole trend window, then bucket by month in Python.
    trend_start_y, trend_start_m = add_months(cur_y, cur_m, -(TREND_MONTHS - 1))
    window_start, _ = month_bounds(trend_start_y, trend_start_m)
    _, window_end = month_bounds(cur_y, cur_m)
    items = query_expenses(window_start, window_end)

    by_month: dict[str, int] = {}
    by_month_cat: dict[str, dict[str, int]] = {}
    for it in items:
        ym = str(it.get("expense_date", ""))[:7]  # YYYY-MM
        cents = to_int(it.get("amount_cents"))
        cat = it.get("category", "otros")
        by_month[ym] = by_month.get(ym, 0) + cents
        month_cats = by_month_cat.setdefault(ym, {})
        month_cats[cat] = month_cats.get(cat, 0) + cents

    # The window's months in chronological order; the current month is last.
    window_months = [
        "{:04d}-{:02d}".format(*add_months(cur_y, cur_m, -back))
        for back in range(TREND_MONTHS - 1, -1, -1)
    ]
    cur_key, prev_key = window_months[-1], f"{prev_y:04d}-{prev_m:02d}"

    cur_items = [it for it in items if str(it.get("expense_date", "")).startswith(cur_key)]
    total_cents = by_month.get(cur_key, 0)
    prev_total_cents = by_month.get(prev_key, 0)
    by_category = by_month_cat.get(cur_key, {})
    trend = [by_month.get(ym, 0) for ym in window_months]

    # Prediction = per-category moving average over the completed months that have
    # data (exclude the current partial month). The sum of categories is the total
    # forecast, so the parts always add up to the whole.
    active_months = [ym for ym in window_months[:-1] if by_month.get(ym, 0) > 0]
    prediction_by_category: dict[str, int] = {}
    if active_months:
        n = len(active_months)
        categories = {c for ym in active_months for c in by_month_cat.get(ym, {})}
        for cat in categories:
            avg = round(sum(by_month_cat.get(ym, {}).get(cat, 0) for ym in active_months) / n)
            if avg > 0:
                prediction_by_category[cat] = avg
    prediction = sum(prediction_by_category.values()) if prediction_by_category else total_cents

    days_elapsed = now.day
    avg_daily = round(total_cents / days_elapsed) if days_elapsed else 0
    top_expense = max((to_int(it.get("amount_cents")) for it in cur_items), default=0)

    return {
        "monthLabel": month_label(cur_y, cur_m),
        "previousMonthLabel": SPANISH_MONTHS[prev_m - 1],
        "predictionMonthLabel": SPANISH_MONTHS[next_m - 1],
        "totalCents": total_cents,
        "previousMonthTotalCents": prev_total_cents,
        "byCategoryCents": by_category,
        "predictionNextMonthCents": prediction,
        "predictionByCategoryCents": prediction_by_category,
        "avgDailyCents": avg_daily,
        "topExpenseCents": top_expense,
        "movementCount": len(cur_items),
        "spendTrend": trend,
        "upcomingEvents": get_upcoming_events(limit=3),
    }


def get_expenses(params: dict[str, str]) -> list[dict[str, Any]]:
    month = params.get("month")  # YYYY-MM
    if month and len(month) == 7:
        year, mon = int(month[:4]), int(month[5:7])
    else:
        now = today()
        year, mon = now.year, now.month
    start_iso, end_iso = month_bounds(year, mon)
    items = query_expenses(start_iso, end_iso)
    items.sort(key=lambda i: i.get("expense_date", ""), reverse=True)
    return [expense_out(it) for it in items]


def get_upcoming_events(limit: int | None = None) -> list[dict[str, Any]]:
    now = today()
    start_iso = now.isoformat()
    end_y, end_m = add_months(now.year, now.month, 4)  # ~120 days ahead
    _, end_iso = month_bounds(end_y, end_m)
    items = query_events(start_iso, end_iso)
    items = [it for it in items if it.get("status") != "cancelled"]
    items.sort(key=lambda i: (i.get("event_date", ""), i.get("event_time", "")))
    events = [event_out(it) for it in items]
    return events[:limit] if limit else events


def get_shopping() -> list[dict[str, Any]]:
    items = query_prefix(SHOPPING_TABLE, "SHOP#")
    # Pending first, then bought; each group oldest-first.
    items.sort(key=lambda i: (i.get("status") != "pending", i.get("created_at", "")))
    return [shopping_out(it) for it in items]


def get_notes() -> list[dict[str, Any]]:
    items = query_prefix(NOTES_TABLE, "NOTE#")
    items.sort(key=lambda i: i.get("created_at", ""), reverse=True)
    return [note_out(it) for it in items]


# --- Write handlers (quick-add from the PWA) ---------------------------------


def new_id() -> str:
    return uuid.uuid4().hex[:12].upper()


class BadRequest(Exception):
    """Raised on invalid client input; mapped to HTTP 400."""


def create_shopping(body: dict[str, Any], created_by: str) -> dict[str, Any]:
    item = str(body.get("item", "")).strip()
    if not item:
        raise BadRequest("item is required")
    item_id = new_id()
    record: dict[str, Any] = {
        "PK": HOUSEHOLD_PK,
        "SK": f"SHOP#{item_id}",
        "id": item_id,
        "item": item,
        "status": "pending",
        "created_at": datetime.now(UTC).isoformat(),
        "created_by": created_by,
        "expires_at": int(time.time()) + SHOPPING_TTL_SECONDS,
    }
    quantity = str(body.get("quantity", "")).strip()
    if quantity:
        record["quantity"] = quantity
    table(SHOPPING_TABLE).put_item(Item=record)
    return shopping_out(record)


def create_note(body: dict[str, Any], created_by: str) -> dict[str, Any]:
    content = str(body.get("content", "")).strip()
    if not content:
        raise BadRequest("content is required")
    note_id = new_id()
    record: dict[str, Any] = {
        "PK": HOUSEHOLD_PK,
        "SK": f"NOTE#{note_id}",
        "id": note_id,
        "content": content,
        "created_at": datetime.now(UTC).isoformat(),
        "created_by": created_by,
    }
    title = str(body.get("title", "")).strip()
    if title:
        record["title"] = title
    table(NOTES_TABLE).put_item(Item=record)
    return note_out(record)


def create_event(body: dict[str, Any], created_by: str) -> dict[str, Any]:
    title = str(body.get("title", "")).strip()
    event_date = str(body.get("eventDate", "")).strip()
    event_type = str(body.get("eventType", "otros")).strip()
    if not title:
        raise BadRequest("title is required")
    try:
        d = date.fromisoformat(event_date)
    except ValueError as exc:
        raise BadRequest("eventDate must be ISO YYYY-MM-DD") from exc
    if event_type not in EVENT_TYPES:
        event_type = "otros"

    event_id = new_id()
    ttl = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp() + EVENT_TTL_DAYS * 86400)
    record: dict[str, Any] = {
        "PK": HOUSEHOLD_PK,
        "SK": f"EVENT#{event_date}#{event_id}",
        "id": event_id,
        "title": title,
        "event_date": event_date,
        "event_type": event_type,
        "status": "pending",
        "created_at": datetime.now(UTC).isoformat(),
        "created_by": created_by,
        "expires_at": ttl,
    }
    event_time = str(body.get("eventTime", "")).strip()
    if event_time:
        record["event_time"] = event_time
    location = str(body.get("location", "")).strip()
    if location:
        record["location"] = location
    table(EVENTS_TABLE).put_item(Item=record)
    return event_out(record)


# --- Mutations (update / delete from the PWA) --------------------------------


def delete_shopping(item_id: str) -> dict[str, Any]:
    table(SHOPPING_TABLE).delete_item(Key={"PK": HOUSEHOLD_PK, "SK": f"SHOP#{item_id}"})
    return {"status": "deleted", "id": item_id}


def set_shopping_status(item_id: str, status: str) -> dict[str, Any]:
    if status not in ("pending", "bought"):
        raise BadRequest("status must be 'pending' or 'bought'")
    table(SHOPPING_TABLE).update_item(
        Key={"PK": HOUSEHOLD_PK, "SK": f"SHOP#{item_id}"},
        UpdateExpression="SET #s = :v",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":v": status},
    )
    return {"status": status, "id": item_id}


def delete_note(note_id: str) -> dict[str, Any]:
    table(NOTES_TABLE).delete_item(Key={"PK": HOUSEHOLD_PK, "SK": f"NOTE#{note_id}"})
    return {"status": "deleted", "id": note_id}


def delete_event(event_id: str, event_date: str) -> dict[str, Any]:
    if not event_date:
        raise BadRequest("date query param is required")
    table(EVENTS_TABLE).delete_item(
        Key={"PK": HOUSEHOLD_PK, "SK": f"EVENT#{event_date}#{event_id}"}
    )
    return {"status": "deleted", "id": event_id}


def delete_expense(expense_id: str, expense_date: str) -> dict[str, Any]:
    if not expense_date:
        raise BadRequest("date query param is required")
    table(EXPENSES_TABLE).delete_item(
        Key={"PK": HOUSEHOLD_PK, "SK": f"EXPENSE#{expense_date}#{expense_id}"}
    )
    return {"status": "deleted", "id": expense_id}


# --- HTTP plumbing -----------------------------------------------------------


def respond(status: int, body: Any) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def parse_body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        import base64

        raw = base64.b64decode(raw).decode("utf-8")
    try:
        data = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise BadRequest("invalid JSON body") from exc
    if not isinstance(data, dict):
        raise BadRequest("body must be a JSON object")
    return data


def caller_id(event: dict[str, Any]) -> str:
    """Identify the authenticated user from the Cognito JWT claims (audit trail)."""
    claims = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
    return f"web:{claims.get('email') or claims.get('sub') or 'unknown'}"


def route(event: dict[str, Any], method: str, path: str, params: dict[str, str]) -> dict[str, Any]:
    # Tolerate an optional "/api" prefix (e.g. when fronted by CloudFront).
    path = path.removeprefix("/api").rstrip("/") or "/"

    if method == "GET":
        if path == "/dashboard":
            return respond(200, get_dashboard())
        if path == "/expenses":
            return respond(200, get_expenses(params))
        if path == "/events":
            return respond(200, get_upcoming_events())
        if path == "/shopping":
            return respond(200, get_shopping())
        if path == "/notes":
            return respond(200, get_notes())
        return respond(404, {"error": "Not found"})

    if method == "POST":
        body = parse_body(event)
        who = caller_id(event)
        segments = [s for s in path.split("/") if s]

        # Create: POST /{domain}
        if len(segments) == 1:
            domain = segments[0]
            if domain == "shopping":
                return respond(201, create_shopping(body, who))
            if domain == "notes":
                return respond(201, create_note(body, who))
            if domain == "events":
                return respond(201, create_event(body, who))

        # Item action: POST /{domain}/{id}/{action}. We use POST (not DELETE/PATCH)
        # so the existing API Gateway route + CORS cover it with no extra config.
        if len(segments) == 3:
            domain, item_id, action = segments
            if domain == "shopping" and action == "delete":
                return respond(200, delete_shopping(item_id))
            if domain == "shopping" and action == "status":
                return respond(200, set_shopping_status(item_id, str(body.get("status", ""))))
            if domain == "notes" and action == "delete":
                return respond(200, delete_note(item_id))
            if domain == "events" and action == "delete":
                return respond(200, delete_event(item_id, params.get("date", "")))
            if domain == "expenses" and action == "delete":
                return respond(200, delete_expense(item_id, params.get("date", "")))

        return respond(404, {"error": "Not found"})

    return respond(405, {"error": "Method not allowed"})


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    http = event.get("requestContext", {}).get("http", {})
    method = http.get("method", "GET")
    path = event.get("rawPath", "/")
    params = event.get("queryStringParameters") or {}
    logger.info("pwa-api %s %s", method, path)

    try:
        return route(event, method, path, params)
    except BadRequest as exc:
        return respond(400, {"error": str(exc)})
    except Exception:
        logger.exception("pwa-api error on %s %s", method, path)
        return respond(500, {"error": "Internal error"})
