import unittest

from balance.balance import Balance
from balance.balance_observer import IBalanceObserver
from command.transaction_command import (
    ApplyTransactionCommand,
    ITransactionCommand,
)
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class CountingObserver(IBalanceObserver):
    def __init__(self):
        self.balances = []

    def update(self, balance, transaction):
        self.balances.append(balance.get_balance())


class TestITransactionCommand(unittest.TestCase):

    def test_execute_is_not_implemented(self):
        with self.assertRaises(NotImplementedError):
            ITransactionCommand().execute()

    def test_undo_is_not_implemented(self):
        with self.assertRaises(NotImplementedError):
            ITransactionCommand().undo()


class TestApplyTransactionCommand(unittest.TestCase):

    def setUp(self):
        self.balance = Balance.get_instance()
        self.balance.reset()
        self.balance.clear_observers()

    def tearDown(self):
        self.balance.clear_observers()
        self.balance.reset()

    def test_execute_applies_income(self):
        command = ApplyTransactionCommand(
            self.balance, Transaction(100, TransactionCategory.INCOME)
        )
        command.execute()
        self.assertEqual(self.balance.get_balance(), 100)

    def test_execute_applies_expense(self):
        command = ApplyTransactionCommand(
            self.balance, Transaction(40, TransactionCategory.EXPENSE)
        )
        command.execute()
        self.assertEqual(self.balance.get_balance(), -40)

    def test_undo_reverses_income(self):
        self.balance.add_income(500)
        command = ApplyTransactionCommand(
            self.balance, Transaction(100, TransactionCategory.INCOME)
        )
        command.execute()
        self.assertEqual(self.balance.get_balance(), 600)
        command.undo()
        self.assertEqual(self.balance.get_balance(), 500)

    def test_undo_reverses_expense(self):
        self.balance.add_income(500)
        command = ApplyTransactionCommand(
            self.balance, Transaction(75, TransactionCategory.EXPENSE)
        )
        command.execute()
        self.assertEqual(self.balance.get_balance(), 425)
        command.undo()
        self.assertEqual(self.balance.get_balance(), 500)

    def test_undo_notifies_observers(self):
        observer = CountingObserver()
        self.balance.register_observer(observer)

        command = ApplyTransactionCommand(
            self.balance, Transaction(100, TransactionCategory.INCOME)
        )
        command.execute()
        command.undo()

        self.assertEqual(observer.balances, [100, 0.0])

    def test_command_exposes_its_transaction(self):
        txn = Transaction(10, TransactionCategory.INCOME)
        command = ApplyTransactionCommand(self.balance, txn)
        self.assertIs(command.transaction, txn)

    def test_execute_propagates_invalid_category(self):
        class FakeCategory:
            pass

        command = ApplyTransactionCommand(
            self.balance, Transaction(10, FakeCategory())
        )
        with self.assertRaises(ValueError):
            command.execute()
        self.assertEqual(self.balance.get_balance(), 0.0)

    def test_direct_apply_transaction_still_works(self):
        """The command layer does not replace the plain balance API."""
        self.balance.apply_transaction(
            Transaction(250, TransactionCategory.INCOME)
        )
        self.assertEqual(self.balance.get_balance(), 250)


if __name__ == "__main__":
    unittest.main()
