"""
Family Hub - PWA API Lambda.

REST API used by the Vue PWA. Will be fronted by API Gateway HTTP API
with a Cognito JWT authorizer.

TODO: implement in Phase 5.

Handler: lambda_function.lambda_handler
Runtime: Python 3.13 (arm64)
"""

import json
import logging
import os

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def lambda_handler(event, context):
    """Placeholder — Phase 5 will route /expenses, /events, /dashboard, etc."""
    logger.info("pwa-api invoked (stub): %s", event.get("rawPath"))
    return {
        "statusCode": 501,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"error": "Not implemented yet"}),
    }
