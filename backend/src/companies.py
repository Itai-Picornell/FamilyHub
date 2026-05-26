"""Company domain: model + DynamoDB access + business operations.

Keep everything in one file until it grows past ~200 lines, then split into
companies/{models,repository,service}.py.
"""


# --- Model -------------------------------------------------------------------
# TODO: define Company (Pydantic BaseModel).


# --- Repository (DynamoDB access) --------------------------------------------
# TODO: read/write family-hub-companies via shared.dynamodb.


# --- Service (business operations) -------------------------------------------
# TODO: the functions called from ai.orchestrator and from the Lambda handlers.
