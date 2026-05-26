"""ClockPort — abstract clock to keep use cases testable."""
from abc import ABC


class ClockPort(ABC):
    """Implemented in infrastructure/clock/system_clock.py."""
