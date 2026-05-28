"""
Family Hub Slack Bot - conversation memory.

Persists recent conversation turns per channel in DynamoDB so Claude keeps
context between messages. Auto-expires via DynamoDB TTL after 1h idle.
"""

import time
from datetime import UTC, datetime
from typing import Any

from shared import table

CONVERSATIONS_TABLE = "family-hub-conversations"
MAX_HISTORY_TURNS = 8  # rolling window of user/assistant turns kept
CONVERSATION_TTL_SECONDS = 60 * 60  # forget a conversation after 1h idle


def load(channel: str) -> list[dict[str, Any]]:
    """Load recent turns for a channel (text-only). [] if none or expired.

    We check expires_at ourselves because DynamoDB TTL deletion can lag minutes.
    """
    response = table(CONVERSATIONS_TABLE).get_item(Key={"PK": f"CONV#{channel}"})
    item = response.get("Item")
    if not item:
        return []
    if int(item.get("expires_at", 0)) < int(time.time()):
        return []
    return list(item.get("messages", []))


def save(channel: str, messages: list[dict[str, Any]]) -> None:
    """Persist the last MAX_HISTORY_TURNS turns with a refreshed TTL."""
    table(CONVERSATIONS_TABLE).put_item(
        Item={
            "PK": f"CONV#{channel}",
            "messages": messages[-MAX_HISTORY_TURNS:],
            "expires_at": int(time.time()) + CONVERSATION_TTL_SECONDS,
            "updated_at": datetime.now(UTC).isoformat(),
        }
    )
