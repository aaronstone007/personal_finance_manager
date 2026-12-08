from enum import Enum


class TransactionCategory(Enum):
    """The direction of a transaction: money in or money out."""

    INCOME = "Income"
    EXPENSE = "Expense"
