# transaction_adapter.py

from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TransactionAdapter:
    """
    Object adapter that converts third-party transaction records into the
    internal Transaction type.

    The external record is wrapped rather than subclassed, so the foreign
    class needs no modification and the rest of the application never sees
    its shape.
    """

    _CATEGORY_BY_EXTERNAL_TYPE = {
        "income": TransactionCategory.INCOME,
        "expense": TransactionCategory.EXPENSE,
    }

    def __init__(self, external_transaction):
        """
        Args:
            external_transaction: A third-party record exposing ``amount``
                and a ``typ`` type marker.
        """
        self.external_transaction = external_transaction

    def to_transaction(self):
        """
        Convert an external transaction to a standard Transaction.

        The external record's extra fields (invoice_id, description) are
        dropped because the domain model has nowhere to put them.

        Returns:
            Transaction: The adapted transaction.

        Raises:
            ValueError: If the external type marker has no internal mapping.
        """
        external_type = self.external_transaction.typ
        category = self._CATEGORY_BY_EXTERNAL_TYPE.get(external_type)
        if category is None:
            raise ValueError(
                f"Unsupported external transaction type: {external_type!r}"
            )
        return Transaction(self.external_transaction.amount, category)
