# transaction.py

from transaction.transaction_category import TransactionCategory


class Transaction:
    """Represents a financial transaction with an amount and category."""

    def __init__(self, amount, category: TransactionCategory):
        """
        Args:
            amount: The transaction amount, as a positive number.
            category (TransactionCategory): Whether this is income or expense.
        """
        self.amount = amount
        self.category = category

    def __str__(self):
        """Return a human-readable description of the transaction."""
        return f"Transaction(${self.amount}, category='{self.category}')"

    def __repr__(self):
        """Return the same text as __str__ so test failures stay readable."""
        return self.__str__()

    def __eq__(self, other):
        """
        Compare two transactions by value.

        Returns NotImplemented for unrelated types so that Python falls back
        to identity comparison and yields False instead of raising.
        """
        if not isinstance(other, Transaction):
            return NotImplemented
        return self.amount == other.amount and self.category == other.category

    def __hash__(self):
        """Hash over the same fields used for equality."""
        return hash((self.amount, self.category))
