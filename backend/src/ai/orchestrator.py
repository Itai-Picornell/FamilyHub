"""ConversationOrchestrator — drives the LLM tool-use loop and persists results.

Receives plain text (from Slack or PWA), sends it to Bedrock (via ai/bedrock.py)
with the tools defined in ai/tools.py, and when Claude picks a tool, executes
the matching function from the domain modules (expenses.register_expense, etc.).
"""
