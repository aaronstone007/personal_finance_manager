# balance.py

from transaction.transaction_category import TransactionCategory


class Balance:
    """Singleton to track the balance."""

    _instance = None

    def __new__(cls):
        """
        Return the one and only Balance object.

        Instance control lives here rather than in get_instance() so that even
        a caller who writes Balance() directly receives the shared object.
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """
        Initialize the balance once.

        Guarded by _initialized so a stray Balance() call cannot discard a
        balance that already has transactions applied to it.
        """
        if self._initialized:
            return
        self._net_balance = 0.0
        self._observers = []
        self._initialized = True

    @classmethod
    def get_instance(cls):
        """Return the shared Balance instance."""
        return cls()

    def reset(self):
        """
        Reset the net balance to zero.

        Registered observers are intentionally left in place so that a caller
        which subscribes and then resets does not lose its subscription.
        """
        self._net_balance = 0.0

    def register_observer(self, observer):
        """
        Subscribe an observer to balance updates.

        Registering the same observer twice is a no-op, so an observer is
        never notified more than once per transaction.
        """
        if observer not in self._observers:
            self._observers.append(observer)

    def remove_observer(self, observer):
        """Unsubscribe an observer. Silently ignores unknown observers."""
        if observer in self._observers:
            self._observers.remove(observer)

    def clear_observers(self):
        """Unsubscribe every observer."""
        self._observers.clear()

    def _notify(self, transaction):
        """
        Notify every registered observer of an applied transaction.

        Iterates over a copy so an observer that unsubscribes itself during
        notification cannot corrupt the loop.
        """
        for observer in list(self._observers):
            observer.update(self, transaction)

    def add_income(self, amount):
        """Add income to the balance."""
        self._net_balance += amount

    def add_expense(self, amount):
        """
        Subtract expense from the balance.

        May drive the balance negative, which is permitted.
        """
        self._net_balance -= amount

    def apply_transaction(self, transaction):
        """
        Apply a Transaction object to update the balance.

        The category is validated before any state changes, so a rejected
        transaction leaves the balance untouched and notifies no observers.

        Args:
            transaction (Transaction): The transaction to apply.

        Raises:
            ValueError: If the transaction category is not a member of
                TransactionCategory.
        """
        category = transaction.category
        if not isinstance(category, TransactionCategory):
            raise ValueError(f"Unsupported transaction category: {category!r}")

        if category is TransactionCategory.INCOME:
            self.add_income(transaction.amount)
        else:
            self.add_expense(transaction.amount)

        self._notify(transaction)

    def get_balance(self):
        """Get the current net balance."""
        return self._net_balance

    def summary(self):
        """Return a summary string of the net balance."""
        return f"Net balance: ${self._net_balance:.2f}"
