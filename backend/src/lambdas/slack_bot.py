"""Lambda entry point: family-hub-slack-bot.

Receives Slack Events API webhooks, verifies HMAC, parses events and
interactivity payloads, delegates to ai.orchestrator.
"""
from typing import Any


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    """AWS Lambda handler."""
    raise NotImplementedError
