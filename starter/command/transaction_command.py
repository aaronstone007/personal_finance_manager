# transaction_command.py

from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class ITransactionCommand:
    """Interface for a reversible request against the balance."""

    def execute(self):
        """Carry out the request."""
        raise NotImplementedError("Subclasses must implement execute method.")

    def undo(self):
        """Reverse the effect of execute()."""
        raise NotImplementedError("Subclasses must implement undo method.")


class ApplyTransactionCommand(ITransactionCommand):
    """
    Command that applies one transaction to a balance and can take it back.

    The command retains its own transaction, which is the information the
    balance discards once it has folded the amount into its net total. That
    retained input is what makes undo possible.
    """

    _INVERSE_CATEGORY = {
        TransactionCategory.INCOME: TransactionCategory.EXPENSE,
        TransactionCategory.EXPENSE: TransactionCategory.INCOME,
    }

    def __init__(self, balance, transaction):
        """
        Args:
            balance (Balance): The receiver this command acts on.
            transaction (Transaction): The transaction to apply.
        """
        self._balance = balance
        self._transaction = transaction

    @property
    def transaction(self):
        """The transaction this command applies."""
        return self._transaction

    def execute(self):
        """Apply the transaction to the balance, notifying observers."""
        self._balance.apply_transaction(self._transaction)

    def undo(self):
        """
        Reverse the transaction by applying its inverse.

        Pushing an inverted transaction back through apply_transaction reuses
        the balance's own arithmetic, so the reversal is exact, and it keeps
        observers informed instead of leaving their state stale.
        """
        self._balance.apply_transaction(self._inverse_transaction())

    def _inverse_transaction(self):
        """Build the transaction that cancels this command's transaction."""
        category = self._transaction.category
        if not isinstance(category, TransactionCategory):
            raise ValueError(f"Cannot invert category: {category!r}")
        return Transaction(
            self._transaction.amount,
            self._INVERSE_CATEGORY[category],
        )

    def __str__(self):
        return f"ApplyTransactionCommand({self._transaction})"

    __repr__ = __str__
