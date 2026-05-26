"""Lambda entry point: family-hub-pwa-api.

REST API authenticated with Cognito JWT, fronted by API Gateway HTTP API.
Routes use AWS Lambda Powertools event resolver.
"""
from typing import Any


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    """AWS Lambda handler."""
    raise NotImplementedError
