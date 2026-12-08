"""This module serves as the entry point for the program."""
from balance.balance import Balance
from balance.balance_observer import LowBalanceAlertObserver
from balance.balance_observer import PrintObserver
from command.transaction_command import ApplyTransactionCommand
from command.transaction_invoker import TransactionInvoker
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory
from transaction.transaction_adapter import TransactionAdapter
from transaction.external_income_transaction import ExternalFreelanceIncome

LOW_BALANCE_THRESHOLD = 100


def main():
    print("Adding transactions...")

    # Singleton: every part of the app shares this one balance.
    balance = Balance.get_instance()
    balance.reset()

    # Observer: the balance notifies these on every applied transaction.
    balance.register_observer(PrintObserver())
    low_balance_alert = LowBalanceAlertObserver(
        threshold=LOW_BALANCE_THRESHOLD
    )
    balance.register_observer(low_balance_alert)

    # Create standard transactions
    transactions = [
        Transaction(100, TransactionCategory.INCOME),
        Transaction(50, TransactionCategory.EXPENSE),
        Transaction(200, TransactionCategory.INCOME),
        Transaction(75, TransactionCategory.EXPENSE),
    ]

    # Create an external income transaction (via Adapter pattern)
    freelance_income = ExternalFreelanceIncome(
        1200,
        "INV-98765",
        "Mobile App Project",
    )
    adapter = TransactionAdapter(freelance_income)
    adapted_transaction = adapter.to_transaction()
    print(f"Adapted external income -> {adapted_transaction}")

    all_transactions = transactions + [adapted_transaction]

    # Command: each transaction is applied through a reversible command.
    invoker = TransactionInvoker()
    for transaction in all_transactions:
        invoker.execute(ApplyTransactionCommand(balance, transaction))

    print(f"\nRecorded {len(invoker.history())} transactions.")
    print(f"Balance before undo: ${balance.get_balance():.2f}")

    undone = invoker.undo_last()
    print(f"Undid: {undone}")
    print(f"Balance after undo:  ${balance.get_balance():.2f}")

    # The plain balance API still works for callers that do not need undo.
    print(f"\nApplying a large expense directly (threshold is "
          f"${LOW_BALANCE_THRESHOLD:.2f})...")
    balance.apply_transaction(Transaction(150, TransactionCategory.EXPENSE))
    print(f"Low balance alert active: {low_balance_alert.alert_triggered}")

    print(f"\n{balance.summary()}")


if __name__ == "__main__":
    main()
