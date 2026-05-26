"""AIAssistantPort — abstract interface to the LLM with tool use."""
from abc import ABC


class AIAssistantPort(ABC):
    """Implemented in infrastructure/ai/bedrock_assistant.py."""
