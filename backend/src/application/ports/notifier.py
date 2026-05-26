"""NotifierPort — abstract interface for sending messages to users/channels."""
from abc import ABC


class NotifierPort(ABC):
    """Implemented in infrastructure/messaging/slack_notifier.py."""
