"""Lambda entry point: family-hub-scheduled-tasks.

Triggered by EventBridge Scheduler:
- Sun 20:00  weekly summary
- Daily 09:00 anomaly detection
- Monthly    prediction refresh
"""
from typing import Any


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    """AWS Lambda handler."""
    raise NotImplementedError
