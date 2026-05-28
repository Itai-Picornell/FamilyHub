"""
Family Hub Slack Bot - expenses domain.

DynamoDB access + tool schemas + tool execution for household expenses.
Self-contained: exposes TOOLS (schemas) and execute() (dispatcher).
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from boto3.dynamodb.conditions import Key
from shared import HOUSEHOLD_PK, table, to_eur

TABLE = "family-hub-expenses"
MAX_QUERY_RESULTS = 100  # don't feed huge lists back to Claude

CATEGORIES = [
    "comida",
    "obra",
    "luz",
    "agua",
    "gas",
    "telefono_internet",
    "transporte",
    "ocio",
    "hogar",
    "salud",
    "otros",
]


# --- DynamoDB access ---------------------------------------------------------


def _save(
    *,
    amount_cents: int,
    category: str,
    vendor: str,
    expense_date_iso: str,
    created_by: str,
    description: str | None = None,
) -> str:
    expense_id = uuid.uuid4().hex[:12].upper()
    item: dict[str, Any] = {
        "PK": HOUSEHOLD_PK,
        "SK": f"EXPENSE#{expense_date_iso}#{expense_id}",
        "GSI1PK": f"CATEGORY#{category}",
        "GSI1SK": f"{expense_date_iso}#{expense_id}",
        "id": expense_id,
        "amount_cents": amount_cents,
        "currency": "EUR",
        "category": category,
        "vendor": vendor,
        "expense_date": expense_date_iso,
        "created_at": datetime.now(UTC).isoformat(),
        "created_by": created_by,
    }
    if description:
        item["description"] = description
    table(TABLE).put_item(Item=item)
    return expense_id


def _query(
    start_date_iso: str, end_date_iso: str, category: str | None = None
) -> list[dict[str, Any]]:
    response = table(TABLE).query(
        KeyConditionExpression=Key("PK").eq(HOUSEHOLD_PK)
        & Key("SK").between(f"EXPENSE#{start_date_iso}", f"EXPENSE#{end_date_iso}~"),
    )
    items: list[dict[str, Any]] = response.get("Items", [])
    if category:
        items = [i for i in items if i.get("category") == category]
    return items


def _delete(expense_id: str, expense_date_iso: str) -> bool:
    key = {"PK": HOUSEHOLD_PK, "SK": f"EXPENSE#{expense_date_iso}#{expense_id}"}
    if not table(TABLE).get_item(Key=key).get("Item"):
        return False
    table(TABLE).delete_item(Key=key)
    return True


# --- Tool schemas ------------------------------------------------------------

_REGISTER = {
    "name": "register_expense",
    "description": (
        "Registra un gasto del hogar. Llamar cuando el usuario reporte una compra o pago realizado."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "amount_cents": {
                "type": "integer",
                "description": "Importe en céntimos enteros (6,50€ = 650). Mínimo 1.",
                "minimum": 1,
            },
            "vendor": {
                "type": "string",
                "description": "Tienda, empresa o proveedor (Mercadona, Pedro albañil...).",
                "minLength": 1,
            },
            "category": {
                "type": "string",
                "enum": CATEGORIES,
                "description": "Categoría del gasto.",
            },
            "expense_date": {
                "type": "string",
                "description": "Fecha del gasto en ISO YYYY-MM-DD. Usa hoy si no se menciona.",
                "pattern": r"^\d{4}-\d{2}-\d{2}$",
            },
            "description": {
                "type": "string",
                "description": "Detalle opcional (ej. 'pan, leche y huevos').",
            },
        },
        "required": ["amount_cents", "vendor", "category", "expense_date"],
    },
}

_QUERY = {
    "name": "query_expenses",
    "description": (
        "Consulta los gastos del hogar en un rango de fechas (inclusive). "
        "Usar para responder cuánto se ha gastado, en qué, entre qué fechas."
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
            "category": {
                "type": "string",
                "enum": CATEGORIES,
                "description": "Opcional. Filtra por categoría.",
            },
        },
        "required": ["start_date", "end_date"],
    },
}

_DELETE = {
    "name": "delete_expense",
    "description": (
        "Borra un gasto por id y fecha. Si no tienes el id, usa antes query_expenses."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "expense_id": {"type": "string", "description": "Id del gasto a borrar."},
            "expense_date": {
                "type": "string",
                "description": "Fecha del gasto en ISO YYYY-MM-DD.",
                "pattern": r"^\d{4}-\d{2}-\d{2}$",
            },
        },
        "required": ["expense_id", "expense_date"],
    },
}

TOOLS: list[dict[str, Any]] = [_REGISTER, _QUERY, _DELETE]


# --- Tool execution ----------------------------------------------------------


def execute(name: str, args: dict[str, Any], user_id: str) -> dict[str, Any] | None:
    """Handle an expense tool. Returns a result dict, or None if not ours."""
    if name == "register_expense":
        expense_id = _save(
            amount_cents=args["amount_cents"],
            category=args["category"],
            vendor=args["vendor"],
            expense_date_iso=args["expense_date"],
            created_by=user_id,
            description=args.get("description"),
        )
        return {
            "status": "ok",
            "id": expense_id,
            "amount_eur": to_eur(args["amount_cents"]),
            "vendor": args["vendor"],
            "category": args["category"],
            "date": args["expense_date"],
        }

    if name == "query_expenses":
        items = _query(args["start_date"], args["end_date"], args.get("category"))
        total_eur = round(sum(to_eur(i["amount_cents"]) for i in items), 2)
        if len(items) > MAX_QUERY_RESULTS:
            return {
                "count": len(items),
                "total_eur": total_eur,
                "expenses": [],
                "note": (
                    f"Hay {len(items)} gastos en ese rango, demasiados para listar. "
                    "Devuelvo solo el total. Sugiere un rango más corto o una categoría."
                ),
            }
        expenses = [
            {
                "id": i["id"],
                "date": i["expense_date"],
                "vendor": i["vendor"],
                "category": i["category"],
                "amount_eur": to_eur(i["amount_cents"]),
                "description": i.get("description", ""),
            }
            for i in items
        ]
        return {"count": len(expenses), "total_eur": total_eur, "expenses": expenses}

    if name == "delete_expense":
        deleted = _delete(args["expense_id"], args["expense_date"])
        return {"status": "deleted" if deleted else "not_found", "id": args["expense_id"]}

    return None
