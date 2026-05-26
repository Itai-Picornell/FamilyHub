"""TranscriberPort — abstract interface for audio transcription."""
from abc import ABC


class TranscriberPort(ABC):
    """Implemented in infrastructure/transcription/whisper_adapter.py."""
