"""
Family Hub Slack Bot - notes domain.

DynamoDB access + tool schemas + tool execution for shared household notes.
No TTL — notes are permanent until deleted.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from boto3.dynamodb.conditions import Key
from shared import HOUSEHOLD_PK, table

TABLE = "family-hub-notes"
MAX_RESULTS = 50


# --- DynamoDB access ---------------------------------------------------------


def _add(content: str, title: str | None, created_by: str) -> str:
    note_id = uuid.uuid4().hex[:12].upper()
    record: dict[str, Any] = {
        "PK": HOUSEHOLD_PK,
        "SK": f"NOTE#{note_id}",
        "id": note_id,
        "content": content,
        "created_at": datetime.now(UTC).isoformat(),
        "created_by": created_by,
    }
    if title:
        record["title"] = title
    table(TABLE).put_item(Item=record)
    return note_id


def _list(query: str | None = None) -> list[dict[str, Any]]:
    response = table(TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK) & Key("SK").begins_with("NOTE#"),
    )
    items: list[dict[str, Any]] = response.get("Items", [])
    if query:
        q = query.lower()
        items = [
            i
            for i in items
            if q in i.get("content", "").lower() or q in i.get("title", "").lower()
        ]
    items.sort(key=lambda i: i.get("created_at", ""), reverse=True)  # newest first
    return items[:MAX_RESULTS]


def _delete(note_id: str) -> bool:
    key = {"PK": HOUSEHOLD_PK, "SK": f"NOTE#{note_id}"}
    if not table(TABLE).get_item(Key=key).get("Item"):
        return False
    table(TABLE).delete_item(Key=key)
    return True


# --- Tool schemas ------------------------------------------------------------

_ADD = {
    "name": "add_note",
    "description": "Guarda una nota compartida del hogar.",
    "input_schema": {
        "type": "object",
        "properties": {
            "content": {"type": "string", "description": "Texto de la nota.", "minLength": 1},
            "title": {"type": "string", "description": "Título corto opcional."},
        },
        "required": ["content"],
    },
}

_LIST = {
    "name": "list_notes",
    "description": (
        "Lista o busca notas. Sin 'query' devuelve las más recientes; con 'query' "
        "filtra por palabra en el título o el contenido."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Palabra opcional para buscar."},
        },
    },
}

_DELETE = {
    "name": "delete_note",
    "description": "Borra una nota por su id. Si no tienes el id, usa antes list_notes.",
    "input_schema": {
        "type": "object",
        "properties": {"note_id": {"type": "string", "description": "Id de la nota."}},
        "required": ["note_id"],
    },
}

TOOLS: list[dict[str, Any]] = [_ADD, _LIST, _DELETE]


# --- Tool execution ----------------------------------------------------------


def execute(name: str, args: dict[str, Any], user_id: str) -> dict[str, Any] | None:
    """Handle a notes tool. Returns a result dict, or None if not ours."""
    if name == "add_note":
        note_id = _add(args["content"], args.get("title"), user_id)
        return {"status": "ok", "id": note_id}

    if name == "list_notes":
        items = _list(args.get("query"))
        return {
            "count": len(items),
            "notes": [
                {
                    "id": i["id"],
                    "title": i.get("title", ""),
                    "content": i["content"],
                    "created_at": i.get("created_at", ""),
                }
                for i in items
            ],
        }

    if name == "delete_note":
        ok = _delete(args["note_id"])
        return {"status": "deleted" if ok else "not_found", "id": args["note_id"]}

    return None
