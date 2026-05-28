"""
Family Hub Slack Bot - shared helpers.

Constants, cached AWS clients, SSM secrets and small utilities used across
the bot's modules. Imported by everything; imports nothing of our own.
"""

import os
from functools import cache
from typing import Any

import boto3

# --- Config (from Lambda env vars, with fallbacks) ---------------------------

AWS_REGION: str = os.environ.get("AWS_REGION", "eu-south-2")
HOUSEHOLD_ID: str = os.environ.get("HOUSEHOLD_ID", "default")
HOUSEHOLD_PK: str = f"HOUSEHOLD#{HOUSEHOLD_ID}"


# --- Cached AWS clients (one per container) ----------------------------------


@cache
def ssm_client() -> Any:
    return boto3.client("ssm", region_name=AWS_REGION)


@cache
def bedrock_client() -> Any:
    return boto3.client("bedrock-runtime", region_name=AWS_REGION)


@cache
def table(name: str) -> Any:
    """Return a cached DynamoDB Table resource by exact table name."""
    return boto3.resource("dynamodb", region_name=AWS_REGION).Table(name)


# --- SSM secrets -------------------------------------------------------------


@cache
def get_secret(name: str) -> str:
    """Read a SecureString parameter from SSM, decrypted. Cached per container."""
    response = ssm_client().get_parameter(Name=name, WithDecryption=True)
    return str(response["Parameter"]["Value"])


# --- Small utilities ---------------------------------------------------------


def to_eur(cents: Any) -> float:
    """DynamoDB returns Number as Decimal; normalize cents to euros (float)."""
    return float(cents) / 100
