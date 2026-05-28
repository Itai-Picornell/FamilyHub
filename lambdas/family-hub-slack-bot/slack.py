"""
Family Hub Slack Bot - Slack integration.

HMAC verification of incoming webhooks and outbound chat.postMessage.
"""

import hashlib
import hmac
import json
import logging
import re
import time
import urllib.request

from shared import get_secret

logger = logging.getLogger()

# SSM parameter paths.
SSM_BOT_TOKEN = "/family-hub/slack/bot-token"
SSM_SIGNING_SECRET = "/family-hub/slack/signing-secret"

# Slack endpoints + HMAC scheme.
CHAT_POST_URL = "https://slack.com/api/chat.postMessage"
SIG_VERSION = "v0"
REPLAY_WINDOW_SECONDS = 60 * 5  # reject requests older than 5 min (replay protection)
HTTP_TIMEOUT_SECONDS = 5


def signing_secret() -> str:
    return get_secret(SSM_SIGNING_SECRET)


def bot_token() -> str:
    return get_secret(SSM_BOT_TOKEN)


def verify_signature(headers: dict[str, str], body: str) -> bool:
    """Verify the request came from Slack (HMAC SHA256 over `v0:<ts>:<body>`)."""
    timestamp = headers.get("x-slack-request-timestamp", "")
    signature = headers.get("x-slack-signature", "")

    if not timestamp or not signature:
        return False
    try:
        if abs(time.time() - int(timestamp)) > REPLAY_WINDOW_SECONDS:
            return False
    except ValueError:
        return False

    base_string = f"{SIG_VERSION}:{timestamp}:{body}".encode()
    digest = hmac.new(signing_secret().encode(), base_string, hashlib.sha256).hexdigest()
    expected = f"{SIG_VERSION}={digest}"

    return hmac.compare_digest(expected, signature)


def download_file(url_private: str) -> bytes:
    """Download a Slack file from its url_private, authenticated with the bot token.

    Slack file URLs are private; they require the bot token in the Authorization
    header. Used to fetch image uploads (e.g. receipt photos).
    """
    request = urllib.request.Request(
        url_private,
        headers={"Authorization": f"Bearer {bot_token()}"},
    )
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:  # noqa: S310
        return bytes(response.read())


def to_slack_mrkdwn(text: str) -> str:
    """Convert common Markdown to Slack mrkdwn so messages render cleanly.

    Slack uses *single asterisks* for bold (not **double**), _underscores_ for
    italics, and has no Markdown headers. We sanitize the most common cases as
    a safety net on top of instructing Claude to use mrkdwn directly.
    """
    # **bold** / __bold__  →  *bold*
    text = re.sub(r"\*\*(.+?)\*\*", r"*\1*", text)
    text = re.sub(r"__(.+?)__", r"*\1*", text)
    # Markdown headers (#, ##, ...) at line start  →  *bold line*
    text = re.sub(r"^#{1,6}\s+(.+)$", r"*\1*", text, flags=re.MULTILINE)
    return text


def send_message(channel: str, text: str) -> None:
    """Post a message via chat.postMessage, normalized to Slack mrkdwn."""
    text = to_slack_mrkdwn(text)
    payload = json.dumps({"channel": channel, "text": text}).encode()
    request = urllib.request.Request(
        CHAT_POST_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {bot_token()}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:  # noqa: S310
        result = json.loads(response.read())

    if not result.get("ok"):
        logger.error("Slack chat.postMessage failed: %s", result)
