"""
Family Hub - Scheduled Tasks Lambda.

Triggered by EventBridge Scheduler:
- Sun 20:00  weekly summary  → posts to #familia channel
- 09:00      anomaly detection → DMs the user if there are anomalies
- Monthly    prediction refresh

TODO: implement in Phase 3.

Handler: lambda_function.lambda_handler
Runtime: Python 3.13 (arm64)
"""

import logging
import os

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def lambda_handler(event, context):
    """Placeholder — dispatch on event['job'] in Phase 3.

    Expected event shape from EventBridge Scheduler:
      {"job": "weekly_summary" | "detect_anomalies" | "refresh_predictions"}
    """
    job = event.get("job", "unknown")
    logger.info("scheduled-tasks invoked (stub): job=%s", job)
    return {"statusCode": 200, "body": "noop"}
