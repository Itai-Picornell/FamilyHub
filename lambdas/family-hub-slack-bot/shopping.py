"""
Family Hub Slack Bot - shopping list domain.

DynamoDB access + tool schemas + tool execution for the shopping list.
Items auto-archive via DynamoDB TTL 30 days after creation.
"""

import time
import uuid
from datetime import UTC, datetime
from typing import Any

from boto3.dynamodb.conditions import Key
from shared import HOUSEHOLD_PK, table

TABLE = "family-hub-shopping"
TTL_SECONDS = 30 * 24 * 60 * 60  # 30 days


# --- DynamoDB access ---------------------------------------------------------


def _add(item: str, quantity: str | None, created_by: str) -> str:
    item_id = uuid.uuid4().hex[:12].upper()
    record: dict[str, Any] = {
        "PK": HOUSEHOLD_PK,
        "SK": f"SHOP#{item_id}",
        "id": item_id,
        "item": item,
        "status": "pending",
        "created_at": datetime.now(UTC).isoformat(),
        "created_by": created_by,
        "expires_at": int(time.time()) + TTL_SECONDS,
    }
    if quantity:
        record["quantity"] = quantity
    table(TABLE).put_item(Item=record)
    return item_id


def _list(status: str | None = "pending") -> list[dict[str, Any]]:
    response = table(TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK) & Key("SK").begins_with("SHOP#"),
    )
    items: list[dict[str, Any]] = response.get("Items", [])
    if status:
        items = [i for i in items if i.get("status") == status]
    items.sort(key=lambda i: i.get("created_at", ""))
    return items


def _mark_bought(item_id: str) -> bool:
    key = {"PK": HOUSEHOLD_PK, "SK": f"SHOP#{item_id}"}
    if not table(TABLE).get_item(Key=key).get("Item"):
        return False
    table(TABLE).update_item(
        Key=key,
        UpdateExpression="SET #s = :bought",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":bought": "bought"},
    )
    return True


def _remove(item_id: str) -> bool:
    key = {"PK": HOUSEHOLD_PK, "SK": f"SHOP#{item_id}"}
    if not table(TABLE).get_item(Key=key).get("Item"):
        return False
    table(TABLE).delete_item(Key=key)
    return True


# --- Tool schemas ------------------------------------------------------------

_ADD = {
    "name": "add_shopping_item",
    "description": "Añade un artículo a la lista de la compra.",
    "input_schema": {
        "type": "object",
        "properties": {
            "item": {"type": "string", "description": "Artículo (ej. 'leche').", "minLength": 1},
            "quantity": {"type": "string", "description": "Cantidad opcional (ej. '2 litros')."},
        },
        "required": ["item"],
    },
}

_LIST = {
    "name": "list_shopping",
    "description": "Muestra la lista de la compra. Por defecto solo los pendientes.",
    "input_schema": {
        "type": "object",
        "properties": {
            "status": {
                "type": "string",
                "enum": ["pending", "bought"],
                "description": "Opcional. 'pending' (defecto) o 'bought'.",
            },
        },
    },
}

_MARK = {
    "name": "mark_shopping_bought",
    "description": (
        "Marca un artículo como comprado. Si no tienes el id, usa antes list_shopping."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"item_id": {"type": "string", "description": "Id del artículo."}},
        "required": ["item_id"],
    },
}

_REMOVE = {
    "name": "remove_shopping_item",
    "description": (
        "Quita un artículo de la lista. Si no tienes el id, usa antes list_shopping."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"item_id": {"type": "string", "description": "Id del artículo."}},
        "required": ["item_id"],
    },
}

TOOLS: list[dict[str, Any]] = [_ADD, _LIST, _MARK, _REMOVE]


# --- Tool execution ----------------------------------------------------------


def execute(name: str, args: dict[str, Any], user_id: str) -> dict[str, Any] | None:
    """Handle a shopping tool. Returns a result dict, or None if not ours."""
    if name == "add_shopping_item":
        item_id = _add(args["item"], args.get("quantity"), user_id)
        return {"status": "ok", "id": item_id, "item": args["item"]}

    if name == "list_shopping":
        items = _list(args.get("status", "pending"))
        return {
            "count": len(items),
            "items": [
                {
                    "id": i["id"],
                    "item": i["item"],
                    "quantity": i.get("quantity", ""),
                    "status": i["status"],
                }
                for i in items
            ],
        }

    if name == "mark_shopping_bought":
        ok = _mark_bought(args["item_id"])
        return {"status": "bought" if ok else "not_found", "id": args["item_id"]}

    if name == "remove_shopping_item":
        ok = _remove(args["item_id"])
        return {"status": "removed" if ok else "not_found", "id": args["item_id"]}

    return None
