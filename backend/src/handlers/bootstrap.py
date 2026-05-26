"""Composition root — wires domain ports to infrastructure adapters.

This is the ONLY place where infrastructure adapters are instantiated and
injected into use cases. Domain and application layers must remain free of
AWS / Slack / OpenAI imports.
"""
