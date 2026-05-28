"""
Family Hub Slack Bot - events domain.

DynamoDB access + tool schemas + tool execution for calendar events.
Self-contained: exposes TOOLS (schemas) and execute() (dispatcher).
Events auto-archive via DynamoDB TTL 90 days after their date.
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

from boto3.dynamodb.conditions import Key
from shared import HOUSEHOLD_PK, table, to_eur

TABLE = "family-hub-events"
TTL_DAYS = 90

# ASCII values — Claude maps "cumpleaños" → "cumpleanos".
TYPES = ["obra", "cita", "cumpleanos", "recordatorio", "personal", "otros"]
STATUSES = ["pending", "done", "cancelled"]


# --- DynamoDB access ---------------------------------------------------------


def _ttl(event_date_iso: str) -> int:
    """Unix timestamp at which the event auto-archives (event date + N days)."""
    d = date.fromisoformat(event_date_iso)
    midnight = datetime(d.year, d.month, d.day, tzinfo=UTC)
    return int((midnight + timedelta(days=TTL_DAYS)).timestamp())


def _save(
    *,
    title: str,
    event_date_iso: str,
    event_type: str,
    created_by: str,
    event_time: str | None = None,
    description: str | None = None,
    location: str | None = None,
    expected_cost_cents: int | None = None,
) -> str:
    event_id = uuid.uuid4().hex[:12].upper()
    item: dict[str, Any] = {
        "PK": HOUSEHOLD_PK,
        "SK": f"EVENT#{event_date_iso}#{event_id}",
        "id": event_id,
        "title": title,
        "event_date": event_date_iso,
        "event_type": event_type,
        "status": "pending",
        "created_at": datetime.now(UTC).isoformat(),
        "created_by": created_by,
        "expires_at": _ttl(event_date_iso),
    }
    if event_time:
        item["event_time"] = event_time
    if description:
        item["description"] = description
    if location:
        item["location"] = location
    if expected_cost_cents is not None:
        item["expected_cost_cents"] = expected_cost_cents
    table(TABLE).put_item(Item=item)
    return event_id


def _query(
    start_date_iso: str,
    end_date_iso: str,
    status: str | None = None,
    event_type: str | None = None,
) -> list[dict[str, Any]]:
    response = table(TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK)
        & Key("SK").between(f"EVENT#{start_date_iso}", f"EVENT#{end_date_iso}~"),
    )
    items: list[dict[str, Any]] = response.get("Items", [])
    if status:
        items = [i for i in items if i.get("status") == status]
    if event_type:
        items = [i for i in items if i.get("event_type") == event_type]
    return items


def _mark_done(event_id: str, event_date_iso: str) -> bool:
    key = {"PK": HOUSEHOLD_PK, "SK": f"EVENT#{event_date_iso}#{event_id}"}
    if not table(TABLE).get_item(Key=key).get("Item"):
        return False
    table(TABLE).update_item(
        Key=key,
        UpdateExpression="SET #s = :done",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":done": "done"},
    )
    return True


def _delete(event_id: str, event_date_iso: str) -> bool:
    key = {"PK": HOUSEHOLD_PK, "SK": f"EVENT#{event_date_iso}#{event_id}"}
    if not table(TABLE).get_item(Key=key).get("Item"):
        return False
    table(TABLE).delete_item(Key=key)
    return True


# --- Tool schemas ------------------------------------------------------------

_REGISTER = {
    "name": "register_event",
    "description": (
        "Registra un evento futuro en el calendario del hogar: cita, cumpleaños, "
        "venida de un proveedor de la obra, recordatorio de pago, plan personal."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "Título breve (ej. 'Viene Pedro a la pared').",
                "minLength": 1,
            },
            "event_date": {
                "type": "string",
                "description": "Fecha del evento en ISO YYYY-MM-DD.",
                "pattern": r"^\d{4}-\d{2}-\d{2}$",
            },
            "event_type": {
                "type": "string",
                "enum": TYPES,
                "description": "Tipo. 'cumpleaños' se mapea a 'cumpleanos'.",
            },
            "event_time": {"type": "string", "description": "Hora opcional HH:MM (24h)."},
            "description": {"type": "string", "description": "Detalle opcional."},
            "location": {"type": "string", "description": "Lugar opcional."},
            "expected_cost_cents": {
                "type": "integer",
                "description": "Coste previsto en céntimos, si aplica (600€ = 60000).",
                "minimum": 1,
            },
        },
        "required": ["title", "event_date", "event_type"],
    },
}

_QUERY = {
    "name": "query_events",
    "description": (
        "Consulta eventos del calendario en un rango de fechas. Usar para "
        "'¿qué tengo esta semana?', '¿qué pendientes hay?', '¿cuándo viene X?'."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "start_date": {
                "type": "string",
                "description": "Fecha de inicio ISO YYYY-MM-DD (inclusive).",
                "pattern": r"^\d{4}-\d{2}-\d{2}$",
            },
            "end_date": {
                "type": "string",
                "description": "Fecha de fin ISO YYYY-MM-DD (inclusive).",
                "pattern": r"^\d{4}-\d{2}-\d{2}$",
            },
            "status": {
                "type": "string",
                "enum": STATUSES,
                "description": "Opcional. Filtra por estado.",
            },
            "event_type": {
                "type": "string",
                "enum": TYPES,
                "description": "Opcional. Filtra por tipo.",
            },
        },
        "required": ["start_date", "end_date"],
    },
}

_MARK_DONE = {
    "name": "mark_event_done",
    "description": (
        "Marca un evento como hecho. Si no tienes el id, usa antes query_events."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "event_id": {"type": "string", "description": "Id del evento."},
            "event_date": {
                "type": "string",
                "description": "Fecha del evento en ISO YYYY-MM-DD.",
                "pattern": r"^\d{4}-\d{2}-\d{2}$",
            },
        },
        "required": ["event_id", "event_date"],
    },
}

_DELETE = {
    "name": "delete_event",
    "description": (
        "Borra/cancela un evento por id y fecha. Si no tienes el id, usa antes query_events."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "event_id": {"type": "string", "description": "Id del evento."},
            "event_date": {
                "type": "string",
                "description": "Fecha del evento en ISO YYYY-MM-DD.",
                "pattern": r"^\d{4}-\d{2}-\d{2}$",
            },
        },
        "required": ["event_id", "event_date"],
    },
}

TOOLS: list[dict[str, Any]] = [_REGISTER, _QUERY, _MARK_DONE, _DELETE]


# --- Tool execution ----------------------------------------------------------


def execute(name: str, args: dict[str, Any], user_id: str) -> dict[str, Any] | None:
    """Handle an event tool. Returns a result dict, or None if not ours."""
    if name == "register_event":
        event_id = _save(
            title=args["title"],
            event_date_iso=args["event_date"],
            event_type=args["event_type"],
            created_by=user_id,
            event_time=args.get("event_time"),
            description=args.get("description"),
            location=args.get("location"),
            expected_cost_cents=args.get("expected_cost_cents"),
        )
        return {
            "status": "ok",
            "id": event_id,
            "title": args["title"],
            "date": args["event_date"],
            "type": args["event_type"],
        }

    if name == "query_events":
        items = _query(
            args["start_date"], args["end_date"], args.get("status"), args.get("event_type")
        )
        events = [
            {
                "id": i["id"],
                "title": i["title"],
                "date": i["event_date"],
                "time": i.get("event_time", ""),
                "type": i["event_type"],
                "status": i["status"],
                "location": i.get("location", ""),
                "description": i.get("description", ""),
                "expected_cost_eur": (
                    to_eur(i["expected_cost_cents"]) if "expected_cost_cents" in i else None
                ),
            }
            for i in items
        ]
        return {"count": len(events), "events": events}

    if name == "mark_event_done":
        done = _mark_done(args["event_id"], args["event_date"])
        return {"status": "done" if done else "not_found", "id": args["event_id"]}

    if name == "delete_event":
        deleted = _delete(args["event_id"], args["event_date"])
        return {"status": "deleted" if deleted else "not_found", "id": args["event_id"]}

    return None
