"""Project-wide helpers: config, clock, DynamoDB client, exceptions.

Anything used from more than one domain lives here.
"""
from datetime import UTC, datetime


# --- Clock -------------------------------------------------------------------
def now_utc() -> datetime:
    """Single source of time. Mock this in tests if needed."""
    return datetime.now(UTC)


# --- Settings ----------------------------------------------------------------
# TODO: Pydantic Settings here when we need env-driven config.


# --- Secrets -----------------------------------------------------------------
# TODO: AWS Secrets Manager helpers (family-hub-* prefix).


# --- DynamoDB client ---------------------------------------------------------
# TODO: shared boto3 resource/table accessors.


# --- Exceptions --------------------------------------------------------------
class FamilyHubError(Exception):
    """Base for domain errors we throw on purpose."""
