"""Abstract repository (port) for Expense."""
from abc import ABC


class ExpenseRepository(ABC):
    """Port — implemented in infrastructure/persistence."""
